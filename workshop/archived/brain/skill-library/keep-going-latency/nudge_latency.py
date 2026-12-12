"""nudge_latency - every "keep going" nudge Max had to type, how long the session sat idle before it, and why the
assistant had stopped (backs the keep-going-latency skill).

A NUDGE is a real Max prompt (prompt-genealogy's rule: a user record that is not a tool result, sidechain or meta,
system reminders stripped, not starting with "<" / "This session is being continued" / ...) that STARTS with
keep going / keep working / continue / proceed / go on / carry on, or with an upper-case MORE, or that is at most
--max-len characters and contains one of them anywhere.
IDLE GAP = the prompt's timestamp minus the end of the assistant's previous turn: the last system turn_duration
record before it when present, else the last assistant or tool-result record.
STOP REASON, from the previous turn (first match wins):
  blocked-tool     the turn's last tool result was an error that says denied / permission / blocked / hook /
                   user doesn't want to proceed
  api-error        the turn ended on an API error / out of usage credits / rate limit (no tool involved)
  waiting-agent    the turn launched an Agent/Task or background command that had not notified back, or the last
                   assistant text says it is waiting (still running, when it finishes / reports, wakes me ...)
  asked-question   the last assistant text ends with "?" or asks (should I / want me to / which option / let me know)
  claimed-done     the last assistant text claims completion (done, complete, finished, all pass, landed, shipped)
  said-continuing  the text says it will keep going ("continuing unless you steer") yet the turn ended
  other            none of the above (a plain stop mid-work, a summary, an interrupt)
Gaps above --absence minutes (default 30) are counted as returns after an absence. Stop reasons are ranked by
count, with median and total idle minutes.

    python nudge_latency.py [PATHS...] [--max-len 60] [--absence 30] [--list 20] [--json]
    python nudge_latency.py --selftest
PATHS default to ~/.claude/projects (main-thread *.jsonl only; subagents/ is skipped). Streams each file line by
line. Read-only. Exit 0, 2 bad args.
"""
from __future__ import annotations

import json
import re
import statistics
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "prompt-genealogy"))
from genealogy import NOT_MAX, REMINDER, _text  # noqa: E402

WORDS = r"keep (?:going|working|it up)|continue|proceed|go on|carry on"
NUDGE_START = re.compile(rf"^\W*(?:(?i:{WORDS})|MORE)\b")
NUDGE_ANY = re.compile(rf"(?i:\b(?:{WORDS})\b)|\bMORE\b")
BLOCKED = re.compile(r"denied|permission|blocked|hook|doesn.t want to proceed|not allowed|rejected", re.I)
WAITING = re.compile(r"\b(?:waiting (?:on|for)|still (?:running|waiting|going)|will be notified|notif(?:y|ies) me"
                     r"|wakes? me|(?:when|once|as soon as|until) (?:it|they|the \w+|that|this|its \w+ \w+)"
                     r" (?:finish|complete|end|land|report|print|appear|release)"
                     r"|when they report|report back|in the background|is still (?:running|open|on)|still \w+ing"
                     r"|(?:is|are) running(?: now)?|(?:once|when|after|until) (?:\S+ ){0,6}?(?:pass(?:es)?|finish(?:es)?"
                     r"|ends?|arrives?|completes?|is free|comes back|releases)\b|\b\d+ of about \d+)", re.I)
API_ERR = re.compile(r"out of usage credits|API Error|Request ID: req_|overloaded_error|rate limit", re.I)
CONTINUING = re.compile(r"\b(?:continuing unless|I'll keep|I will keep|keep firing|next I'll|moving on to)\b", re.I)
QUESTION = re.compile(r"\?\s*$|\b(?:should I|shall I|want me to|do you want|would you like|which (?:one|option)"
                      r"|let me know|your call|confirm)\b", re.I)
DONE = re.compile(r"\b(?:done|complete[d]?|finished|all (?:\d+ )?(?:checks |tests )?pass(?:ed)?|landed|shipped"
                  r"|nothing (?:left|remaining))\b", re.I)
ORDER = ["blocked-tool", "api-error", "waiting-agent", "asked-question", "claimed-done", "said-continuing", "other"]


def _ts(s: str):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def classify(turn: dict) -> str:
    text = (turn.get("text") or "").strip()
    err = turn.get("err")
    if err is not None and BLOCKED.search(err):
        return "blocked-tool"
    if API_ERR.search(text[-400:]):
        return "api-error"
    if turn.get("launched", 0) > turn.get("notified", 0):
        return "waiting-agent"
    if re.search(r"\?\s*$", text):
        return "asked-question"
    if WAITING.search(text[-800:]):
        return "waiting-agent"
    if QUESTION.search(text[-600:]):
        return "asked-question"
    if DONE.search(text[-800:]):
        return "claimed-done"
    if CONTINUING.search(text[-600:]):
        return "said-continuing"
    return "other"


def is_nudge(text: str, max_len: int) -> bool:
    return bool(NUDGE_START.search(text) or (len(text) <= max_len and NUDGE_ANY.search(text)))


def files_of(paths) -> list:
    out = []
    for p in map(Path, paths):
        if p.is_dir():
            out += [f for f in sorted(p.rglob("*.jsonl")) if "subagents" not in f.parts]
        elif p.is_file():
            out.append(p)
    return out


def scan(paths, max_len: int = 60) -> dict:
    nudges, prompts, seen, queued = [], 0, set(), set()
    for f in files_of(paths):
        turn = {"text": "", "err": None, "end": None, "launched": 0, "notified": 0}
        try:
            fh = f.open(encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for raw in fh:
                try:
                    rec = json.loads(raw)
                except ValueError:
                    continue
                if not isinstance(rec, dict) or rec.get("isSidechain"):
                    continue
                typ, ts = rec.get("type"), _ts(rec.get("timestamp", ""))
                if typ == "system" and rec.get("subtype") == "turn_duration" and ts:
                    turn["end"] = ts
                    continue
                msg = rec.get("message") if isinstance(rec.get("message"), dict) else {}
                c = msg.get("content")
                if typ == "assistant" and isinstance(c, list):
                    for b in c:
                        if not isinstance(b, dict):
                            continue
                        if b.get("type") == "text" and b.get("text", "").strip():
                            turn["text"] = b["text"]
                        elif b.get("type") == "tool_use":
                            inp = b.get("input") if isinstance(b.get("input"), dict) else {}
                            if b.get("name") in ("Agent", "Task") or inp.get("run_in_background"):
                                turn["launched"] += 1
                            turn["err"] = None
                    if ts:
                        turn["end"] = ts
                    continue
                att = rec.get("attachment") if typ == "attachment" else None
                if (isinstance(att, dict) and att.get("type") == "queued_command" and att.get("commandMode") == "prompt"
                        and (att.get("origin") or {}).get("kind", "human") == "human"
                        and isinstance(att.get("prompt"), str) and att["prompt"].strip()):
                    # typed while Claude worked (2026-10-27: was skipped): a prompt, never a nudge (nobody waited)
                    if att["prompt"].strip()[:300] not in queued:
                        queued.add(att["prompt"].strip()[:300])
                        prompts += 1
                    continue
                if typ != "user" or rec.get("isMeta"):
                    continue
                if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                    for b in c:
                        if isinstance(b, dict) and b.get("type") == "tool_result":
                            turn["err"] = _text(b.get("content")) if b.get("is_error") else None
                    if ts:
                        turn["end"] = ts
                    continue
                text = REMINDER.sub("", _text(c)).strip()
                if "<task-notification>" in text:
                    turn["notified"] += 1
                    continue
                if not text or text.startswith(NOT_MAX):
                    continue
                key = (str(rec.get("timestamp"))[:16], text[:300])
                if key in seen or text[:300] in queued:     # a queued prompt replayed as a user row counts once
                    continue
                seen.add(key)
                prompts += 1
                if is_nudge(text, max_len) and ts:
                    gap = (ts - turn["end"]).total_seconds() / 60 if turn["end"] else None
                    nudges.append({"ts": str(rec.get("timestamp"))[:16].replace("T", " "),
                                   "session": str(rec.get("sessionId") or f.stem)[:8], "prompt": text[:80],
                                   "gap_min": round(gap, 1) if gap is not None else None,
                                   "reason": classify(turn), "last_text": " ".join(turn["text"].split())[-160:]})
                turn = {"text": "", "err": None, "end": turn["end"], "launched": 0, "notified": 0}
    return {"prompts": prompts, "nudges": nudges}


def rank(rep: dict, absence: float = 30) -> list:
    rows = []
    for r in ORDER:
        gaps = [n["gap_min"] for n in rep["nudges"] if n["reason"] == r and n["gap_min"] is not None]
        cnt = sum(n["reason"] == r for n in rep["nudges"])
        rows.append({"reason": r, "count": cnt, "median_gap_min": round(statistics.median(gaps), 1) if gaps else None,
                     "total_idle_min": round(sum(gaps), 1), "after_absence": sum(g > absence for g in gaps)})
    rows.sort(key=lambda x: (-x["count"], -x["total_idle_min"]))
    return rows


def render(rep: dict, ranked: list, absence: float, n_list: int) -> str:
    nd = rep["nudges"]
    out = [f"# {len(nd)} nudge(s) in {rep['prompts']} Max prompts "
           f"({sum((n['gap_min'] or 0) > absence for n in nd)} after an absence > {absence:g} min)",
           f"{'stop reason':16s} {'count':>5s} {'median idle':>12s} {'total idle':>11s} {'after absence':>14s}"]
    for r in ranked:
        med = "-" if r["median_gap_min"] is None else f"{r['median_gap_min']:.1f} min"
        out.append(f"{r['reason']:16s} {r['count']:5d} {med:>12s} {r['total_idle_min']:>7.0f} min {r['after_absence']:>14d}")
    out.append(f"## latest {min(n_list, len(nd))}")
    for n in sorted(nd, key=lambda n: n["ts"])[-n_list:]:
        out.append(f"{n['ts']} [{n['session']}] gap {n['gap_min']} min  {n['reason']:14s} "
                   f"\"{n['prompt'][:40]}\" <- ...{n['last_text'][-90:]}")
    return "\n".join(out)


def _selftest() -> bool:
    ok = {}

    def a(ts, *blocks):
        return {"type": "assistant", "timestamp": ts, "sessionId": "s1", "message": {"content": list(blocks)}}

    def u(ts, content):
        return {"type": "user", "timestamp": ts, "sessionId": "s1", "message": {"content": content}}

    def end(ts):
        return {"type": "system", "subtype": "turn_duration", "timestamp": ts}
    T = "2026-10-16T10:%02d:00Z"
    recs = [
        u(T % 0, "build the thing"), a(T % 1, {"type": "text", "text": "All 9 checks pass. Done."}), end(T % 2),
        u(T % 12, "keep going"),                                                    # 10 min, claimed-done
        a(T % 13, {"type": "tool_use", "name": "Agent", "input": {"prompt": "x"}}),
        a(T % 13, {"type": "text", "text": "Launched the builder; I'll report when it lands."}), end(T % 14),
        u(T % 50, "continue please"),                                               # 36 min, waiting-agent
        a(T % 51, {"type": "tool_use", "name": "Bash", "input": {"command": "rm x"}}),
        u(T % 51, [{"type": "tool_result", "is_error": True, "content": "Permission to use Bash has been denied."}]),
        end(T % 52),
        u(T % 55, "proceed"),                                                       # 3 min, blocked-tool
        a(T % 56, {"type": "text", "text": "Should I also delete the cache?"}), end(T % 57),
        u(T % 58, "MORE"),                                                          # 1 min, asked-question
        a(T % 59, {"type": "text", "text": "Here is a summary of the plan for tomorrow and the open items."}),
        u(T % 59, "<task-notification>done</task-notification>"),
        u(T % 59, "please continue the refactor of the module and also write a long explanation of why it matters"),
        {"type": "attachment", "timestamp": T % 59, "attachment": {"type": "queued_command", "prompt": "and the docs",
                                                                   "commandMode": "prompt", "origin": {"kind": "human"}}},
        u(T % 59, "and the docs"),                                                  # the queued prompt replayed
        u("not-a-time", "keep going"),                                              # planted bad timestamp
    ]
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "s1.jsonl"
        p.write_text("\n".join(json.dumps(r) for r in recs) + "\n{broken json\n", encoding="utf-8")
        (Path(td) / "s1" / "subagents").mkdir(parents=True)
        (Path(td) / "s1" / "subagents" / "a.jsonl").write_text(json.dumps(u(T % 1, "keep going")) + "\n",
                                                                encoding="utf-8")
        rep = scan([td])
        nd = rep["nudges"]
        got = [(n["reason"], n["gap_min"]) for n in nd]
        ok["planted known answer: 4 nudges with gaps 10/36/3/1 min from the turn_duration end"] = (
            [g for _, g in got] == [10.0, 36.0, 3.0, 1.0])
        ok["stop reasons classified claimed-done, waiting-agent, blocked-tool, asked-question"] = (
            [r for r, _ in got] == ["claimed-done", "waiting-agent", "blocked-tool", "asked-question"])
        ok["a long prompt that only mentions 'continue' mid-sentence is not a nudge"] = len(nd) == 4
        ok["task notifications and subagent transcripts are not Max prompts; a queued one counts once"] = rep["prompts"] == 8
        ok["planted bad input: a bad timestamp and a broken JSON line are skipped, not fatal"] = (
            all(n["ts"] != "not-a-time" for n in nd))
        rk = {r["reason"]: r for r in rank(rep, 30)}
        ok["ranking counts the 36-min gap as one return after an absence"] = (
            rk["waiting-agent"]["after_absence"] == 1 and sum(r["after_absence"] for r in rk.values()) == 1)
        ok["text-only stops: a background wait, an API error and 'continuing unless you steer' are told apart"] = (
            classify({"text": "The full check is still running; I land once it passes."}) == "waiting-agent"
            and classify({"text": "API Error: overloaded_error"}) == "api-error"
            and classify({"text": "Built 4 more lenses. Continuing unless you steer."}) == "said-continuing")
        ok["lower-case 'more' inside a sentence is not a nudge, upper-case MORE is"] = (
            not is_nudge("tell me more about it", 60) and is_nudge("MORE", 60))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    argv = list(argv)
    opts = {"--max-len": 60, "--absence": 30.0, "--list": 20}
    for k, d in opts.items():
        if k in argv:
            i = argv.index(k)
            opts[k] = type(d)(argv[i + 1])
            del argv[i:i + 2]
    paths = [a for a in argv if not a.startswith("--")] or [str(Path.home() / ".claude" / "projects")]
    if not files_of(paths):
        print("bad args: no transcript files found", file=sys.stderr)
        return 2
    rep = scan(paths, opts["--max-len"])
    ranked = rank(rep, opts["--absence"])
    if "--json" in argv:
        print(json.dumps({"prompts": rep["prompts"], "ranked": ranked, "nudges": rep["nudges"]}, indent=1))
    else:
        print(render(rep, ranked, opts["--absence"], opts["--list"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
