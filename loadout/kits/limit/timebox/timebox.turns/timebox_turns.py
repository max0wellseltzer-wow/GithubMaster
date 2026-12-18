"""timebox.turns: after N tool calls in one session, says once (and once more at 2N): more turns do not make the answer right.

    PostToolUse hook:  python -S -B .claude/hooks/timebox_turns.py --hook
    python timebox_turns.py --selftest

Why: measured on workshop/bench/usage.txt on 2026-12-18 (runs the API killed left out): cost rises about turns^0.8 to
turns^1.1 for every model, and right-rate does not rise with turns. By model it differs: haiku's right-rate peaks at
3-7 turns (87%) and falls to 55% past 34 (law pright~turns[haiku] in workshop/bench/laws.txt, holds in 89% of arms);
sonnet's is flat. So past the threshold the session reads, once: stop, state what blocks the Done check, re-brief or ask.
The threshold is per model: `haiku` (10) in timebox_turns.json, else `after` (20). The model is read from the end of
the session's transcript (its last assistant line); unknown means `after`.
Counts every PostToolUse call per session_id (kept in the git folder as timebox-turns.json). At the threshold, and
again at twice it, it answers with that note; every other call stays silent. The threshold is `after` in
timebox_turns.json (default 20), read from <repo>/.claude/ first, then beside the hook. Fails open: any error is silence.
Cost every session: 0 at start; one small json read and write per tool call, under 50 ms (selftest times it).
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
WHY = {"haiku": "haiku's right-rate peaks at 3-7 turns, 87%, and falls to 55% past 34",
       "": "sonnet's right-rate is flat with turns"}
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
    bad = ["spoke before the threshold"] * any(out[:2])
    bad += ["did not say it at the threshold"] * ("3 tool calls" not in out[2] or "Done check" not in out[2])
    bad += ["spoke again between 1x and 2x"] * any(out[3:5])
    bad += ["did not say it again at 2x"] * ("6 tool calls" not in out[5])
    bad += ["spoke after 2x"] * bool(out[6])
    bad += ["another session shared the count"] * bool(said(reply(ev("s2"))))
    bad += [f"too slow: {ms:.0f} ms per call"] * (ms > 50)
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
