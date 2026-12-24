"""timebox.turns: after N tool calls in one session, says once (and once more at 2N): more turns do not make the answer right.

    PostToolUse hook:  python -S -B .claude/hooks/timebox_turns.py --hook
    python timebox_turns.py --selftest

Why: measured on workshop/bench/usage.txt on 2026-12-18 (runs the API killed left out): cost rises about turns^0.8 to
turns^1.1 for every model, and right-rate does not rise with turns. Corrected 2026-12-23: this said haiku's right-rate
falls from 87% at 3-7 turns to 55% past 34. Pooled it does, but the long runs are mostly the hard exams: on the same
question, haiku's runs past 34 turns were as right as its runs of 3-7 (-0.1 points, 8 questions), and sonnet's were level
too (+1.2 points, 10 questions). Laws pright~turns[*] in workshop/bench/laws.txt are retired for it. What still holds is
the cost, so past the threshold the session reads, once: stop, state what blocks the Done check, re-brief or ask.
The threshold is per model (haiku's 10 was chosen from that pooled fall, and has no evidence of its own now): `haiku` (10) in timebox_turns.json, else `after` (20). The model is read from the end of
the session's transcript (its last assistant line); unknown means `after`.
Counts every PostToolUse call per session_id (kept in the git folder as timebox-turns.json). At the threshold, and
again at twice it, it answers with that note; every other call stays silent. The threshold is `after` in
timebox_turns.json (default 20), read from <repo>/.claude/ first, then beside the hook. Fails open: any error is silence.
Cost every session: 0 at start; per tool call three questions to git (the checkout, and its git folder for the read
and for the write) and one small json read and write. The time is git's: 11 to 16 ms a call on Linux (git answers in
about 4 ms), 51 to 71 ms on the Windows runner (about 20 ms to start each git there; CI runs of 2026-12-19). The
selftest holds it to three git calls and to 50 ms beyond what those take on the machine it runs on.
Measured: not measured (the evidence above is the usage.txt fit, not a bench arm of this piece).
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, CONFIG, DEFAULT = "timebox-turns.json", "timebox_turns.json", 20
NOTE = ("[timebox.turns] {n} tool calls in this session{who}. More turns do not make the answer more right (usage.txt: "
        "{why}, and cost rises with them). Stop, say what blocks the Done check, then re-brief or ask the person.")
WHY = {"haiku": "on one question, haiku's long runs were as right as its short ones",
       "": "on one question, sonnet's long runs were as right as its short ones"}
MODEL = re.compile(r'"model"\s*:\s*"claude-([a-z]+)')
TAIL = 65536   # bytes of the transcript's end read for the model: the last assistant line names it


def family(ev: dict) -> str:
    """The session's model family (haiku, sonnet, opus, fable) from the end of its transcript; "" when unknown."""
    try:
        with open(ev["transcript_path"], "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - TAIL))
            found = MODEL.findall(f.read().decode("utf-8", "replace"))
        return found[-1] if found else ""
    except (OSError, KeyError, TypeError):
        return ""


def threshold(top: Path, model: str = "") -> int:
    """`<model>` from timebox_turns.json when the session's model has its own line, else `after`."""
    for place in (top / ".claude" / CONFIG, HERE / CONFIG):
        try:
            config = json.loads(place.read_text(encoding="utf-8"))
            return max(1, int(config.get(model) or config["after"]))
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
    model = family(ev)
    after = threshold(top, model)
    if n not in (after, 2 * after):
        return None
    return kit.context("PostToolUse", NOTE.format(n=n, who=f" ({model})" if model else "", why=WHY.get(model, WHY[""])))


def selftest() -> int:
    top = kit.sandbox()
    (top / ".claude").mkdir(exist_ok=True)
    (top / ".claude" / CONFIG).write_text('{"after": 3}', encoding="utf-8")
    ev = lambda sid="s1", **kw: {"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": sid, **kw}
    said = lambda r: ((r or {}).get("hookSpecificOutput") or {}).get("additionalContext", "")
    t0 = time.perf_counter()
    out = [said(reply(ev())) for _ in range(7)]
    ms = (time.perf_counter() - t0) * 1000 / 7
    asked, run = [], kit.subprocess.run                  # how many programs one call starts, and what one costs here
    kit.subprocess.run = lambda *a, **kw: (asked.append(a), run(*a, **kw))[1]
    try:
        reply(ev("timed"))
    finally:
        kit.subprocess.run = run
    t0 = time.perf_counter()
    for _ in range(7):
        kit.git(top, "rev-parse", "--show-toplevel")
    git_ms = (time.perf_counter() - t0) * 1000 / 7
    bad = ["spoke before the threshold"] * any(out[:2])
    bad += ["did not say it at the threshold"] * ("3 tool calls" not in out[2] or "Done check" not in out[2])
    bad += ["spoke again between 1x and 2x"] * any(out[3:5])
    bad += ["did not say it again at 2x"] * ("6 tool calls" not in out[5])
    bad += ["spoke after 2x"] * bool(out[6])
    bad += ["another session shared the count"] * bool(said(reply(ev("s2"))))
    # Until 2026-12-19 the bound was 50 ms flat: true on Linux (about 12 ms), never on Windows, where starting git
    # three times is 51 to 71 ms by itself. The piece's own share stays bound at 50 ms; git's is measured, and counted.
    bad += [f"one call started {len(asked)} programs (3 git questions at most)"] * (len(asked) > 3)
    bad += [f"too slow: {ms:.0f} ms per call, {git_ms:.0f} ms of it for each of git's {len(asked)}"] * (ms > 50 + len(asked) * git_ms)
    (top / ".claude" / CONFIG).write_text('{"after": 3, "haiku": 2}', encoding="utf-8")
    tr = top / "t.jsonl"
    tr.write_text('{"type":"assistant","message":{"model":"claude-sonnet-5-5"}}\n'
                  '{"type":"assistant","message":{"model":"claude-haiku-5-5"}}\n', encoding="utf-8")
    hk = [said(reply(ev("h1", transcript_path=str(tr)))) for _ in range(3)]
    bad += ["a haiku session did not hear it at its own threshold"] * ("2 tool calls" not in hk[1] or "haiku" not in hk[1])
    bad += ["a haiku session heard the general threshold"] * bool(hk[2])
    bad += ["a missing transcript did not fall back to after"] * bool(said(reply(ev("h2", transcript_path=str(top / "none")))))
    (top / ".claude" / CONFIG).write_text("not json", encoding="utf-8")
    bad += ["bad config did not fall back to 20"] * (threshold(top) != DEFAULT)
    bad += ["spoke on a non-PostToolUse event"] * (reply({"hook_event_name": "Stop", "cwd": str(top)}) is not None)
    return kit.report("TIMEBOX TURNS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
