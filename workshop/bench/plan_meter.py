"""plan_meter: read the plan's usage meter (5-hour and weekly windows) at no model cost, log each reading, and say
how many percent points a bench arm moved it, or why that number cannot be trusted.

    python -B workshop/bench/plan_meter.py read                  one free reading, appended to the log
    python -B workshop/bench/plan_meter.py read --paid           if the free ways are null: one tiny haiku call
    python -B workshop/bench/plan_meter.py delta [A B] [--own ID]  points between two log readings (default -2 -1)
    python -B workshop/bench/plan_meter.py behaviors             save the CLI's own weekly attribution of usage
    python -B workshop/bench/plan_meter.py --selftest

Where a reading comes from, in order (research note r15):
    get_usage     one control request (skip_behaviors) on stream-json stdin to a headless CLI started in an empty
                  folder with project settings only. No model call, cost 0, about 0.5 s (seen live). Answers
                  rate_limits.{five_hour,seven_day,...}.{utilization 0-100, resets_at ISO}; null on a login with no
                  plan (this container: subscription_type null).
    cached        ~/.claude.json key cachedUsageUtilization {fetchedAtMs, utilization}: what the CLI last fetched,
                  with its age. Free, no network; as old as the CLI's last fetch (read in code, key absent here).
    events        rate_limit_event lines of a stream-json run: unifiedWindows.{name}.utilization as a FRACTION 0-1
                  and resetsAt in epoch seconds. Comes only with a model call: the bench feeds the run it already
                  made (from_events); `read --paid` buys one haiku reply for it through the bench's own sitter
                  (benchGHM.exam_ask). Here only seven_day arrives, in one-point steps.
Every reading is held in percent points (0-100, two decimals) and epoch seconds, whatever the source said.

A reading also records the sessions on this machine whose transcript was written in the last hour (`seen`, by
session id, with the time) and how many in the last 5 minutes (`live`): the meter is shared by every session of
the account, so a delta is the arm's own only when nothing else ran between the two readings. The meter read
itself keeps no transcript (--no-session-persistence).

bracket(before, after, own) gives the row keys the bench writes: plan_before, plan_after, plan_delta (points),
plan_window, plan_source, plan_void. plan_void is None or the reason: 'null meter' (a side has no window),
'window reset' (resets_at moved or passed), 'other sessions: N' (transcripts written between the readings by
sessions not in `own`: the bench passes the session ids of its own runs), 'cache not refreshed' (both from the same
cached fetch), 'too long to check: N s' (the readings are further apart than `seen` reaches back). The 5-hour
window is used when both sides have it (it moves faster), else seven_day. plan_source is 'a+b' when the two
readings came from different sources (an events reading moves in whole points, get_usage in hundredths).

until(run, k, reader) repeats an arm until the meter moves k points, for runs per point. It spends plan: it is
Max's to start, and it starts nothing when the first reading is null.

The log is one JSON line per reading in the git common dir of this repo (ghm-meter.jsonl; shared by worktrees,
never committed), else in the Claude config dir. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
NULL = "meter not available on this login"
WINDOWS = ("five_hour", "seven_day", "seven_day_opus", "seven_day_sonnet", "seven_day_oauth_apps",
           "seven_day_overage_included")
LIVE_S = 300          # a transcript written this recently is a live session
SEEN_S = 3600         # how far back `seen` keeps session write times
RESET_SLACK = 120     # resets_at may be rounded differently between reads; a move beyond this is a reset
CLI_ARGS = ["-p", "--model", "haiku", "--setting-sources", "project", "--input-format", "stream-json",
            "--output-format", "stream-json", "--verbose", "--no-session-persistence"]


def config() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def logfile() -> Path:
    try:
        done = subprocess.run(["git", "-C", str(HERE), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                              capture_output=True, text=True, timeout=10)
        if done.returncode == 0 and done.stdout.strip():
            return Path(done.stdout.strip()) / "ghm-meter.jsonl"
    except (OSError, subprocess.SubprocessError):
        pass
    return config() / "ghm-meter.jsonl"


def epoch(value) -> int | None:
    """resets_at as epoch seconds: get_usage gives ISO text, rate_limit_event gives seconds."""
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return int(value / 1000) if value > 1e11 else int(value)
    try:
        return int(datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp())
    except ValueError:
        return None


def windows(limits, scale: float = 1.0) -> dict:
    """{name: {pct, resets}} from a rate_limits or unifiedWindows mapping; scale 100 turns fractions to points."""
    out = {}
    for name, w in (limits or {}).items():
        if name in WINDOWS and isinstance(w, dict) and isinstance(w.get("utilization"), (int, float)):
            out[name] = {"pct": round(w["utilization"] * scale, 2),
                         "resets": epoch(w.get("resets_at", w.get("resetsAt")))}
    return out


def ask(request: dict, cli: list[str] | None = None, timeout: float = 45) -> dict:
    """Send one control request to a headless CLI in an empty folder; no user message, so no model call.
    Returns {response, events, seconds}; response is None when no control_response came in time."""
    if cli is None:
        found = os.environ.get("GHM_CLAUDE") or shutil.which("claude")
        if not found:
            raise OSError("claude CLI not found on PATH (set GHM_CLAUDE)")
        cli = [found, *CLI_ARGS]
    folder = tempfile.mkdtemp(prefix="ghm-meter-")
    start = time.monotonic()
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "CLAUDECODE")}
    proc = subprocess.Popen(cli, cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", env=env)
    lines: queue.Queue = queue.Queue()

    def pump():
        for text in proc.stdout:
            lines.put(text)
        lines.put(None)
    threading.Thread(target=pump, daemon=True).start()
    rid = "ghm-meter-%d" % os.getpid()
    response, events = None, []
    try:
        proc.stdin.write(json.dumps({"type": "control_request", "request_id": rid, "request": request}) + "\n")
        proc.stdin.flush()
        deadline = start + timeout
        while time.monotonic() < deadline:
            try:
                text = lines.get(timeout=max(0.05, deadline - time.monotonic()))
            except queue.Empty:
                break
            if text is None:
                break
            try:
                event = json.loads(text)
            except ValueError:
                continue
            events.append(event)
            if event.get("type") == "control_response" and (event.get("response") or {}).get("request_id") == rid:
                response = (event["response"].get("response") or {})
                break
    finally:
        try:
            proc.stdin.close()
        except OSError:
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        shutil.rmtree(folder, ignore_errors=True)
    return {"response": response, "events": events, "seconds": round(time.monotonic() - start, 2)}


def cached(home: Path | None = None, now: float | None = None) -> dict:
    """A reading from ~/.claude.json cachedUsageUtilization, or {} when the key is absent or unreadable."""
    now = time.time() if now is None else now
    base = Path(os.environ["CLAUDE_CONFIG_DIR"]) if os.environ.get("CLAUDE_CONFIG_DIR") and home is None else (
        home or Path.home())
    try:
        held = json.loads((base / ".claude.json").read_text(encoding="utf-8")).get("cachedUsageUtilization")
    except (OSError, ValueError, AttributeError):
        return {}
    if not isinstance(held, dict):
        return {}
    found = windows(held.get("utilization") if isinstance(held.get("utilization"), dict) else held)
    if not found:
        return {}
    fetched = held.get("fetchedAtMs")
    return {"source": "cached", "windows": found, "fetched_ms": fetched,
            "age_s": round(now - fetched / 1000) if isinstance(fetched, (int, float)) else None}


def from_events(events) -> dict:
    """A reading from the rate_limit_event lines of a stream-json run (the newest value per window), or {}."""
    found = {}
    for event in events or []:
        if isinstance(event, dict) and event.get("type") == "rate_limit_event":
            info = event.get("rate_limit_info") or {}
            found.update(windows(info.get("unifiedWindows"), 100))
            if not info.get("unifiedWindows") and isinstance(info.get("utilization"), (int, float)):
                found.update(windows({info.get("rateLimitType"): info}, 100))
    return {"source": "events", "windows": found} if found else {}


def sessions(now: float | None = None, base: Path | None = None) -> dict:
    """{session id: last write time} of transcripts written in the last SEEN_S seconds (subagents count as their
    session)."""
    now = time.time() if now is None else now
    root = (base or config()) / "projects"
    seen: dict = {}
    for pattern, depth in (("*/*.jsonl", 0), ("*/*/subagents/*.jsonl", 2)):
        for path in root.glob(pattern):
            try:
                at = path.stat().st_mtime
            except OSError:
                continue
            if now - at <= SEEN_S:
                sid = path.stem if depth == 0 else path.parents[1].name
                seen[sid] = max(seen.get(sid, 0), round(at, 1))
    return seen


def bought() -> tuple[list, float | None]:
    """One haiku reply bought for its rate_limit_event: the bench's own sitter (benchGHM.exam_ask) in an empty
    folder, its stream read back from the file the sitter keeps. Returns (events, list cost)."""
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import benchGHM

    folder = Path(tempfile.mkdtemp(prefix="ghm-meter-paid-"))
    try:
        got = benchGHM.exam_ask(folder, "Reply with the single word ok. Use no tool.", "haiku")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    events = []
    try:
        for text in Path(got["usage"]["transcript"]).read_text(encoding="utf-8").splitlines():
            try:
                events.append(json.loads(text))
            except ValueError:
                continue
    except (OSError, KeyError, TypeError):
        events = [{"type": "rate_limit_event", "rate_limit_info": {"unifiedWindows": {
            name: {"utilization": v} for name, v in (got.get("usage") or {}).get("plan_used", {}).items()}}}]
    return events, got.get("cost")


def read(asker=None, now: float | None = None, home: Path | None = None, base: Path | None = None,
         paid: bool = False, payer=None) -> dict:
    """One reading: get_usage, else the cached value, else (paid only) one haiku reply's rate_limit_event."""
    asker = asker or ask
    now = time.time() if now is None else now
    row: dict = {"kind": "read", "at": round(now, 1)}
    try:
        got = asker({"subtype": "get_usage", "skip_behaviors": True})
        answer = got.get("response") or {}
        row["read_s"] = got.get("seconds")
    except OSError as e:
        answer, row["error"] = {}, str(e)
    row["subscription"] = answer.get("subscription_type")
    found = windows(answer.get("rate_limits"))
    if found:
        row.update(source="get_usage", windows=found)
    else:
        row.update(cached(home, now) or {"source": None, "windows": {}})
    if not row["windows"] and paid:
        events, row["paid_usd"] = (payer or bought)()
        row.update(from_events(events) or {})
    seen = sessions(now, base)
    row["live"] = sum(1 for at in seen.values() if now - at <= LIVE_S)
    row["seen"] = seen
    if not row["windows"]:
        row["note"] = NULL
    return row


def pick(before: dict, after: dict) -> str:
    a, b = before.get("windows") or {}, after.get("windows") or {}
    for name in ("five_hour", "seven_day"):
        if name in a and name in b:
            return name
    return next((n for n in ("five_hour", "seven_day") if n in b or n in a), "")


def bracket(before: dict | None, after: dict | None, own=()) -> dict:
    """The bench row keys for an arm run between two readings (see the module text)."""
    before, after = before or {}, after or {}
    name = pick(before, after)
    a = (before.get("windows") or {}).get(name) or {}
    b = (after.get("windows") or {}).get(name) or {}
    sources = [s for s in (before.get("source"), after.get("source")) if s]
    row = {"plan_before": a.get("pct"), "plan_after": b.get("pct"), "plan_delta": None, "plan_window": name or None,
           "plan_source": "+".join(dict.fromkeys(sources)) or None, "plan_void": None}
    if not a or not b:
        row["plan_void"] = "null meter"
        return row
    row["plan_delta"] = round(b["pct"] - a["pct"], 2)
    start, end = before.get("at") or 0, after.get("at") or 0
    foreign = sorted(sid for sid, at in (after.get("seen") or {}).items() if start < at <= end and sid not in set(own))
    if a.get("resets") and b.get("resets") and abs(a["resets"] - b["resets"]) > RESET_SLACK or (
            a.get("resets") and end > a["resets"]):
        row["plan_void"] = "window reset"
    elif foreign:
        row["plan_void"] = "other sessions: %d" % len(foreign)
    elif end - start > SEEN_S:
        # `seen` keeps only the last SEEN_S seconds, so a session that wrote early in a longer bracket is not seen
        row["plan_void"] = "too long to check: %d s" % (end - start)
    elif before.get("source") == after.get("source") == "cached" and before.get("fetched_ms") == after.get(
            "fetched_ms"):
        row["plan_void"] = "cache not refreshed"
    return row


def until(run, k: float, reader=None, most: int = 20, own=()) -> dict:
    """Repeat run() until the meter moves k points. run() may return session ids of its own runs (not foreign)."""
    reader = reader or read
    own = set(own)
    before = reader()
    if not before.get("windows"):
        return {"runs": 0, "void": "null meter", "note": NULL}
    out = {"runs": 0, "void": None}
    for n in range(1, most + 1):
        ids = run() or ()
        own.update([ids] if isinstance(ids, str) else ids)
        now = reader()
        got = bracket(before, now, own)
        # each step is checked for other sessions on its own, so a run of steps longer than SEEN_S stays checkable
        step = bracket(last, now, own)["plan_void"] if n > 1 else None
        if (got["plan_void"] or "").startswith("too long"):
            got["plan_void"] = None
        out.update(runs=n, delta=got["plan_delta"], window=got["plan_window"], void=step or got["plan_void"])
        last = now
        if out["void"]:
            return out
        if got["plan_delta"] is not None and got["plan_delta"] >= k:
            out["runs_per_point"] = round(n / got["plan_delta"], 3)
            return out
    out["void"] = "did not move %s points in %d runs" % (k, most)
    return out


def behaviors(asker=None, now: float | None = None) -> dict:
    """The CLI's own attribution of usage over the last day and week (get_usage without skip_behaviors)."""
    got = (asker or ask)({"subtype": "get_usage"})
    held = (got.get("response") or {}).get("behaviors") or {}
    row = {"kind": "behaviors", "at": round(time.time() if now is None else now, 1)}
    for span in ("day", "week"):
        part = held.get(span) or {}
        row[span] = {"requests": part.get("request_count"), "sessions": part.get("session_count"),
                     "behaviors": {b.get("key"): {"pct": b.get("pct"), "count": b.get("count")}
                                   for b in part.get("behaviors") or [] if isinstance(b, dict)},
                     "agents": {a.get("name"): a.get("pct") for a in part.get("agents") or [] if isinstance(a, dict)},
                     "skills": part.get("skills"), "plugins": part.get("plugins"),
                     "mcp_servers": part.get("mcp_servers")}
    if not held:
        row["note"] = "no behaviors in the answer"
    return row


def append(row: dict, path: Path | None = None) -> Path:
    path = path or logfile()
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    return path


def readings(path: Path | None = None) -> list[dict]:
    try:
        rows = [json.loads(x) for x in (path or logfile()).read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, ValueError):
        return []
    return [r for r in rows if r.get("kind", "read") == "read"]


def show(row: dict) -> str:
    if not row.get("windows"):
        return "%s (source tried: get_usage%s; live sessions %s)" % (
            row.get("note") or NULL, ", cached" if "error" not in row else "", row.get("live"))
    parts = ["%s %.2f%%%s" % (n, w["pct"], " resets %s" % datetime.fromtimestamp(w["resets"]).isoformat(
        timespec="minutes") if w.get("resets") else "") for n, w in row["windows"].items()]
    age = " age %ss" % row["age_s"] if row.get("age_s") is not None else ""
    return "%s from %s%s; live sessions %s" % (", ".join(parts), row.get("source"), age, row.get("live"))


def fake_cli(answer: dict) -> list[str]:
    """A stand-in CLI for the selftest: prints a stream opener, then answers each control request with `answer`."""
    code = ("import json,sys\nprint(json.dumps({'type':'autocompact_state'}),flush=True)\nfor line in sys.stdin:\n"
            " e=json.loads(line)\n if e['type']=='control_request':\n"
            "  print(json.dumps({'type':'control_response','response':{'subtype':'success','request_id':"
            "e['request_id'],'response':%r}}),flush=True)\n" % (answer,))
    return [sys.executable, "-S", "-B", "-c", code]


def selftest() -> bool:
    checks = []
    null = {"session": {}, "subscription_type": None, "rate_limits_available": False, "rate_limits": None,
            "behaviors": None}
    plan = {"subscription_type": "max", "rate_limits": {
        "five_hour": {"utilization": 12.5, "resets_at": "2026-11-27T20:00:00+00:00"},
        "seven_day": {"utilization": 40, "resets_at": "2026-12-01T00:00:00Z"}}}
    work = Path(tempfile.mkdtemp(prefix="ghm-meter-test-"))
    try:
        # the process plumbing, against a stand-in CLI
        got = ask({"subtype": "get_usage", "skip_behaviors": True}, cli=fake_cli(null), timeout=20)
        checks.append(("ask: control_response read", got["response"] == null))
        checks.append(("ask: no answer is None", ask({"subtype": "get_usage"}, cli=[sys.executable, "-S", "-c", ""],
                                                     timeout=10)["response"] is None))
        # units
        w = windows(plan["rate_limits"])
        checks.append(("get_usage points kept", w["five_hour"]["pct"] == 12.5 and w["seven_day"]["resets"] ==
                       epoch("2026-12-01T00:00:00+00:00")))
        checks.append(("event fraction to points", windows({"seven_day": {"utilization": 0.57}}, 100)[
            "seven_day"]["pct"] == 57.0))
        checks.append(("epoch from ms and s", epoch(1795701600000) == epoch(1795701600) == 1795701600))
        # sources in order; null login says so
        home = work / "home"
        home.mkdir()
        cfg = work / "cfg"
        (cfg / "projects").mkdir(parents=True)

        def asker(answer):
            return lambda request: {"response": answer, "events": [], "seconds": 0.5}
        now = 1795000000.0
        r = read(asker(null), now, home, cfg)
        checks.append(("null meter named", r["windows"] == {} and r["note"] == NULL and NULL in show(r)))
        (home / ".claude.json").write_text(json.dumps({"cachedUsageUtilization": {
            "fetchedAtMs": (now - 90) * 1000, "utilization": {"five_hour": {"utilization": 30.0,
                                                                            "resets_at": "2026-11-27T20:00:00Z"}}}}))
        r = read(asker(null), now, home, cfg)
        checks.append(("cached fallback with age", r["source"] == "cached" and r["age_s"] == 90))
        r = read(asker(plan), now, home, cfg)
        checks.append(("get_usage first", r["source"] == "get_usage" and r["subscription"] == "max"))
        paid = read(asker(null), now, work / "nohome", cfg, paid=True, payer=lambda: ([
            {"type": "rate_limit_event", "rate_limit_info": {"unifiedWindows": {"seven_day": {"utilization": 0.57}}}},
            {"type": "result", "total_cost_usd": 0.002}], 0.002))
        checks.append(("--paid falls to rate_limit_event", paid["source"] == "events" and paid["paid_usd"] == 0.002))
        # live sessions
        proj = cfg / "projects" / "-x"
        (proj / "s1" / "subagents").mkdir(parents=True)
        for name, age in (("s1.jsonl", 10), ("s2.jsonl", 1000), ("old.jsonl", 9000), ("s1/subagents/a.jsonl", 5)):
            (proj / name).write_text("{}\n")
            os.utime(proj / name, (now - age, now - age))
        seen = sessions(now, cfg)
        checks.append(("sessions seen by id", set(seen) == {"s1", "s2"} and read(asker(plan), now, home, cfg)[
            "live"] == 1))
        # brackets
        a = {"at": 100, "source": "get_usage", "windows": windows(plan["rate_limits"]), "seen": {}}
        b = json.loads(json.dumps(a))
        b["at"] = 200
        b["windows"]["five_hour"]["pct"] = 14.0
        got = bracket(a, b)
        checks.append(("delta in points on five_hour", got["plan_delta"] == 1.5 and got["plan_window"] == "five_hour"
                       and got["plan_void"] is None))
        b["seen"] = {"mine": 150, "theirs": 160, "before": 90}
        checks.append(("other sessions void", bracket(a, b, own={"mine"})["plan_void"] == "other sessions: 1"))
        checks.append(("own sessions not void", bracket(a, b, own={"mine", "theirs"})["plan_void"] is None))
        c = json.loads(json.dumps(b))
        c["seen"] = {}
        c["windows"]["five_hour"]["resets"] += 18000
        checks.append(("window reset void", bracket(a, c)["plan_void"] == "window reset"))
        ev = {"source": "events", "windows": windows({"seven_day": {"utilization": 0.57}}, 100)}
        got = bracket({}, ev)
        checks.append(("null before, event after", got["plan_void"] == "null meter" and got["plan_after"] == 57.0
                       and got["plan_window"] == "seven_day"))
        checks.append(("too long a bracket void", bracket(a, dict(b, seen={}, at=100 + SEEN_S + 1))[
            "plan_void"].startswith("too long")))
        checks.append(("mixed sources named", bracket(a, dict(b, seen={}, source="events"))["plan_source"] ==
                       "get_usage+events"))
        cache = {"source": "cached", "fetched_ms": 5, "windows": a["windows"], "at": 1}
        checks.append(("same cached fetch void", bracket(cache, dict(cache, at=2))["plan_void"] ==
                       "cache not refreshed"))
        # until: stops at k, refuses to start on a null meter
        level = [10.0]

        def reader():
            return {"at": time.time(), "source": "get_usage", "seen": {},
                    "windows": {"five_hour": {"pct": level[0], "resets": None}}}

        def run():
            level[0] += 0.5
            return ["run"]
        got = until(run, 2, reader)
        checks.append(("until k points", got["runs"] == 4 and got["runs_per_point"] == 2.0))
        clock, level[0] = [0.0], 10.0

        def slow():   # 1500 s a step: the whole run is longer than SEEN_S, each step is not
            clock[0] += 1500
            return {"at": clock[0], "source": "get_usage", "seen": {"run-1": clock[0] - 10},
                    "windows": {"five_hour": {"pct": level[0], "resets": None}}}
        got = until(lambda: (level.__setitem__(0, level[0] + 0.5), "run-1")[1], 2, slow)
        checks.append(("until long run, string id own", got.get("runs_per_point") == 2.0 and got["void"] is None))
        spent = []
        got = until(lambda: spent.append(1), 2, lambda: {"windows": {}})
        checks.append(("until refuses a null meter", got["void"] == "null meter" and not spent))
        # behaviors and the log
        week = {"request_count": 494, "session_count": 23, "behaviors": [
            {"key": "subagent_heavy", "pct": 99, "count": 2}, {"key": "workflow", "pct": 80, "count": 351}],
            "agents": [{"name": "workflow-subagent", "pct": 80}]}
        got = behaviors(asker({"behaviors": {"day": week, "week": week}}), now)
        checks.append(("behaviors kept", got["week"]["behaviors"]["subagent_heavy"]["pct"] == 99 and
                       got["week"]["behaviors"]["workflow"]["count"] == 351))
        log = work / "meter.jsonl"
        append(a, log)
        append(got, log)
        append(b, log)
        checks.append(("log readings only", [r["at"] for r in readings(log)] == [100, 200]))
        checks.append(("delta command", main(["delta", "--log", str(log), "--own", "mine", "--own", "theirs"]) == 0))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    bad = [name for name, ok in checks if not ok]
    for name, ok in checks:
        if "-v" in sys.argv or not ok:
            print(("ok   " if ok else "FAIL ") + name)
    print("plan_meter selftest: %d/%d" % (len(checks) - len(bad), len(checks)))
    return not bad


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", nargs="?", choices=("read", "delta", "behaviors"))
    ap.add_argument("refs", nargs="*", type=int, help="delta: two log readings, 1-based or negative (default -2 -1)")
    ap.add_argument("--log", type=Path)
    ap.add_argument("--own", action="append", default=[], help="delta: a session id that is not foreign")
    ap.add_argument("--paid", action="store_true", help="read: one haiku call when the free ways are null")
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if selftest() else 1
    if a.what == "read":
        row = read(paid=a.paid)
        print(show(row))
        if not a.no_log:
            print("logged to %s" % append(row, a.log))
        return 0
    if a.what == "behaviors":
        row = behaviors()
        for span in ("week",):
            part = row[span]
            print("%s: %s requests, %s sessions" % (span, part["requests"], part["sessions"]))
            for key, v in sorted(part["behaviors"].items(), key=lambda kv: -(kv[1]["pct"] or 0)):
                print("  %-20s %3s%%  (%s)" % (key, v["pct"], v["count"]))
            for name, pct in part["agents"].items():
                print("  agent %-14s %3s%%" % (name, pct))
        if row.get("note"):
            print(row["note"])
        if not a.no_log:
            print("logged to %s" % append(row, a.log))
        return 0
    if a.what == "delta":
        rows = readings(a.log)
        refs = a.refs or [-2, -1]
        if len(refs) != 2:
            ap.error("delta takes two readings")
        try:
            pair = [rows[r - 1 if r > 0 else r] for r in refs]
        except IndexError:
            print("the log holds %d readings" % len(rows))
            return 1
        print(json.dumps(bracket(pair[0], pair[1], a.own)))
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
