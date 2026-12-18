"""timebox.turns: after N tool calls in one session, says once (and once more at 2N): more turns do not make the answer right.

    PostToolUse hook:  python -S -B .claude/hooks/timebox_turns.py --hook
    python timebox_turns.py --selftest

Why: measured on workshop/bench/usage.txt on 2026-12-18 (10,977 rows): the number of turns predicts nothing about
whether a run is RIGHT (held-out skill -0.00), while its cost rises about turns^0.8 to turns^1.1. A long run is
dearer, not likelier right. So past the threshold the session reads, once: stop, state what blocks the Done check,
re-brief or ask the person.
Counts every PostToolUse call per session_id (kept in the git folder as timebox-turns.json). At the threshold, and
again at twice it, it answers with that note; every other call stays silent. The threshold is `after` in
timebox_turns.json (default 20), read from <repo>/.claude/ first, then beside the hook. Fails open: any error is silence.
Cost every session: 0 at start; one small json read and write per tool call, under 50 ms (selftest times it).
Measured: not measured (the evidence above is the usage.txt fit, not a bench arm of this piece).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, CONFIG, DEFAULT = "timebox-turns.json", "timebox_turns.json", 20
NOTE = ("[timebox.turns] {n} tool calls in this session. More turns do not make the answer more right (usage.txt: turns "
        "predict nothing about RIGHT, and cost rises with them). Stop, say what blocks the Done check, then re-brief "
        "or ask the person.")


def threshold(top: Path) -> int:
    for place in (top / ".claude" / CONFIG, HERE / CONFIG):
        try:
            return max(1, int(json.loads(place.read_text(encoding="utf-8"))["after"]))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return DEFAULT


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") not in (None, "PostToolUse"):
        return None
    top, sid = kit.root(ev), str(ev.get("session_id") or "-")
    counts = kit.load(top, STATE)
    n = int(counts.get(sid, 0)) + 1
    counts[sid] = n
    kit.save(top, STATE, counts)
    after = threshold(top)
    return kit.context("PostToolUse", NOTE.format(n=n)) if n in (after, 2 * after) else None


def selftest() -> int:
    top = kit.sandbox()
    (top / ".claude").mkdir(exist_ok=True)
    (top / ".claude" / CONFIG).write_text('{"after": 3}', encoding="utf-8")
    ev = lambda sid="s1", **kw: {"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": sid, **kw}
    said = lambda r: ((r or {}).get("hookSpecificOutput") or {}).get("additionalContext", "")
    t0 = time.perf_counter()
    out = [said(reply(ev())) for _ in range(7)]
    ms = (time.perf_counter() - t0) * 1000 / 7
    bad = ["spoke before the threshold"] * any(out[:2])
    bad += ["did not say it at the threshold"] * ("3 tool calls" not in out[2] or "Done check" not in out[2])
    bad += ["spoke again between 1x and 2x"] * any(out[3:5])
    bad += ["did not say it again at 2x"] * ("6 tool calls" not in out[5])
    bad += ["spoke after 2x"] * bool(out[6])
    bad += ["another session shared the count"] * bool(said(reply(ev("s2"))))
    bad += [f"too slow: {ms:.0f} ms per call"] * (ms > 50)
    (top / ".claude" / CONFIG).write_text("not json", encoding="utf-8")
    bad += ["bad config did not fall back to 20"] * (threshold(top) != DEFAULT)
    bad += ["spoke on a non-PostToolUse event"] * (reply({"hook_event_name": "Stop", "cwd": str(top)}) is not None)
    return kit.report("TIMEBOX TURNS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
