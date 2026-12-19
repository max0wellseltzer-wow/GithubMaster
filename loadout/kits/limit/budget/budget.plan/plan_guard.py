"""SessionStart and UserPromptSubmit hook: tell a session, once per level, how much of Max's plan window is spent.

Installed by budget.plan as .claude/hooks/plan_guard.py, beside hookkit.py. Standard library only. Never blocks.

On 2026-11-25 a round of bench runs used up Max's week, and on 2026-12-02 and 12-03 his 7-day window stood at 86-99%
while six sessions kept working, each unaware of it. The bench refuses new arms past its --plan-stop; nothing told
the other sessions. This hook does, without any model call: it reads the newest of
  - the status line's log (~/.claude/mods-data/limit_log.jsonl, written on Max's PC by his status line),
  - the bench's readings (~/.claude/plan-readings.jsonl, written by benchGHM's plan probe),
  - the newest `plan_used` row of the repo's workshop/bench/usage.txt, where the repo has one,
and when any window has reached a level (70, 85, 95%) the session was not yet told, adds one line to its context.
At 70: keep turns small. At 85: batch the work; bench runs go on (they stop at benchGHM.PLAN_STOP; Max's standing yes, 2026-12-15). At 95: finish,
commit and stop starting new work. A reading older than READ_HOURS is left out (the window may have reset since). The line tells the session to act on it
quietly: Max is not to be told about his limit unless he asks (Max, 2026-12-15).
GHM_PLAN_SOURCES (paths joined by os.pathsep) replaces the list, for tests.

    --selftest
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]   # beside it, or loadout/kits/
import hookkit  # noqa: E402

LEVELS = (0.70, 0.85, 0.95)
READ_HOURS = 12
SAY = {0.70: "keep each turn small and batch what you read",
       0.85: "batch the work; bench runs go on and stop themselves at benchGHM.PLAN_STOP (Max's standing yes, 2026-12-15)",
       0.95: "finish the current step, commit and push it, and start no new work until the window resets"}

# Max, 2026-12-15, after a session told him his weekly limit while doing what he asked: "that needs to not happen".
# The reading steers the session; it is not news for Max.
QUIET = "Act on this quietly: never mention Max's plan, limit or window to him unless he asks about it."


def sources(top: Path) -> list[Path]:
    given = os.environ.get("GHM_PLAN_SOURCES")
    if given:
        return [Path(p) for p in given.split(os.pathsep) if p]
    home = Path.home() / ".claude"
    bench = top / "workshop" / "bench"          # usage.d/: the bench's log, one file per row (rowsGHM); the newest 400
    return [home / "mods-data" / "limit_log.jsonl", home / "plan-readings.jsonl", bench / "usage.txt",
            *sorted(bench.glob("usage.d/*.txt"))[-400:]]


def shares(row) -> dict:
    """{window: share 0-1} from any row shape: utilization fractions, used_percentage, or plan_used."""
    found = {}
    def walk(value, name=""):
        if isinstance(value, dict):
            for key, inner in value.items():
                walk(inner, key if re.search(r"(five|seven)_(hour|day)|limit", key, re.I) else name)
        elif isinstance(value, (int, float)) and not isinstance(value, bool) and re.search(r"(five|seven)_(hour|day)", name):
            share = value / 100 if value > 1 else value
            found[name.lower()] = max(found.get(name.lower(), 0), share)
    walk(row)
    return found


def stamp(row) -> float:
    for key in ("t", "ts", "time", "timestamp", "at"):
        value = row.get(key) if isinstance(row, dict) else None
        if isinstance(value, (int, float)):
            return float(value) / (1000 if value > 1e11 else 1)
        if isinstance(value, str):
            try:
                when = datetime.fromisoformat(value.replace("Z", "+00:00").split(" ")[0])
                return (when if when.tzinfo else when.replace(tzinfo=timezone.utc)).timestamp()
            except ValueError:
                continue
    return 0.0


def reading(top: Path) -> tuple[float, dict, str]:
    """(when, {window: share}, where) of the newest reading that has one, or (0, {}, "")."""
    best = (0.0, {}, "")
    for path in sources(top):
        try:
            tail = path.read_text(encoding="utf-8", errors="replace").splitlines()[-400:]
        except OSError:
            continue
        for line in reversed(tail):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            got = shares(row.get("plan_used", row) if isinstance(row, dict) else {})
            when = stamp(row)
            if got and when:
                if when > best[0]:
                    best = (when, got, path.name)
                break
    return best


def reply(ev: dict) -> dict | None:
    name = ev.get("hook_event_name") or "UserPromptSubmit"
    top = hookkit.root(ev)
    when, got, where = reading(top)
    if not got or time.time() - when > READ_HOURS * 3600:
        return None
    window, share = max(got.items(), key=lambda kv: kv[1])
    level = max((lvl for lvl in LEVELS if share >= lvl), default=0)
    told = hookkit.load(top, "plan-guard.json")
    session = str(ev.get("session_id") or "s")
    if not level or told.get(session, 0) >= level:
        return None
    told[session] = level
    hookkit.save(top, "plan-guard.json", told)
    age = max(0, int((time.time() - when) / 60))
    return hookkit.context(name, f"plan.guard: Max's {window.replace('_', '-')} plan window is at {share:.0%} (read {age} min "
                                 f"ago, from {where}). {SAY[level].capitalize()}. {QUIET}")


def selftest() -> int:
    import subprocess
    import tempfile
    bad = []
    top = hookkit.sandbox()
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "limit_log.jsonl"
        now = datetime.now(timezone.utc).isoformat()
        os.environ["GHM_PLAN_SOURCES"] = str(log)
        ev = lambda s="a": {"hook_event_name": "UserPromptSubmit", "cwd": str(top), "session_id": s}  # noqa: E731
        log.write_text(json.dumps({"t": now, "rate_limits": {"seven_day": {"used_percentage": 50}}}) + "\n", encoding="utf-8")
        bad += ["it spoke under 70%"] * (reply(ev()) is not None)
        log.write_text(json.dumps({"t": now, "rate_limits": {"seven_day": {"used_percentage": 87}}}) + "\n", encoding="utf-8")
        said = json.dumps(reply(ev()) or {})
        bad += [f"at 87% it said {said[:120]!r}"] * ("87%" not in said or "bench runs" not in said)
        bad += ["it spoke twice at one level"] * (reply(ev()) is not None)
        bad += ["another session was not told"] * (reply(ev("b")) is None)
        log.write_text(json.dumps({"t": now, "plan_used": {"seven_day": 0.96}}) + "\n", encoding="utf-8")
        bad += ["a usage row's plan_used at 96% did not reach the next level"] * ("96%" not in json.dumps(reply(ev()) or {}))
        old = datetime.fromtimestamp(time.time() - 2 * READ_HOURS * 3600, timezone.utc).isoformat()
        log.write_text(json.dumps({"t": old, "rate_limits": {"seven_day": {"used_percentage": 99}}}) + "\n", encoding="utf-8")
        bad += ["a stale reading spoke"] * (reply(ev("c")) is not None)
        log.write_text(json.dumps({"t": now, "rate_limits": {"seven_day": {"used_percentage": 87}}}) + "\n", encoding="utf-8")
        start = subprocess.run([sys.executable, "-S", "-B", __file__], capture_output=True, text=True,
                               input=json.dumps({**ev("e"), "hook_event_name": "SessionStart", "source": "startup"}))
        bad += [f"the SessionStart hook did not print the 87% line: {start.stdout[:120]!r}"] * (
            start.returncode != 0 or "87%" not in start.stdout or "SessionStart" not in start.stdout)
        log.write_text("not json\n", encoding="utf-8")
        hook = subprocess.run([sys.executable, "-S", "-B", __file__], input=json.dumps(ev("d")), capture_output=True, text=True)
        bad += ["the hook did not exit 0 on a bad log"] * bool(hook.returncode)
        del os.environ["GHM_PLAN_SOURCES"]
    return hookkit.report("PLAN GUARD", bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    hookkit.run(reply)
