"""claims.ahead: Flags outcome claims made before any tool result in the turn.

    Stop hook:  python -S -B .claude/hooks/claims_ahead.py --hook     one line to stderr naming unbacked sentences
    python claims_ahead.py --selftest
    python claims_ahead.py --replay T.jsonl ...    the meter: how often it fires, and how often the next prompt corrects

Card 101, bred from `ledger.cite` x `one-ahead-claims` (crossover). Reads the last turn of the transcript (the lines
after the last user prompt), splits each assistant text into sentences, and names every sentence with an outcome word
(passed, fixed, works, built, done) that has no tool result earlier in the same turn. Never blocks; silent otherwise.
Why: cite checks a claim has a source; this checks the source came first.
Cost every session: one hook run a turn, no bytes at start. Measured: `--replay` (primordial soup child 02, deck's
lace/prophet x claims.ahead) replays transcripts turn by turn and counts how often the next person prompt reads as a
correction (CORRECTS, a word proxy) after a turn it fired on and after one it did not. First reading, 2026-12-15, one
cloud transcript: see workshop/research/2026-12-14_primordial-soup/judging/prophet.md.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

OUTCOME = re.compile(r"\b(?:pass(?:ed|es)?|fixed|works?|working|built|done|succeed(?:ed|s)?|green)\b", re.I)


def unbacked(lines: list) -> list:
    """Outcome sentences in the last turn that come before the first tool result of that turn."""
    msgs = []
    for line in lines:
        try:
            msg = json.loads(line).get("message") or {}
        except (ValueError, AttributeError):
            continue
        parts = msg.get("content")
        if msg.get("role") == "user" and not (isinstance(parts, list) and any(p.get("type") == "tool_result" for p in parts if isinstance(p, dict))):
            msgs = []                                  # a real prompt starts a new turn
        msgs.append((msg.get("role"), parts))
    seen, out = False, []
    for role, parts in msgs:
        for part in parts if isinstance(parts, list) else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_result":
                seen = True
            elif role == "assistant" and part.get("type") == "text" and not seen:
                out += [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", str(part.get("text") or "")) if OUTCOME.search(s)]
    return out


CORRECTS = re.compile(r"\b(?:no|not|wrong|didn'?t|doesn'?t|isn'?t|still|broken|fail(?:ed|s)?|why|actually|again|"
                      r"undo|revert|sabotage|lie|lied)\b", re.I)


def replay(lines: list) -> dict:
    """{fired, quiet}: each a [turns, corrected next] pair. A turn runs from one person prompt to the next."""
    tally, turn = {"fired": [0, 0], "quiet": [0, 0]}, []
    for line in lines:
        try:
            msg = json.loads(line).get("message") or {}
        except (ValueError, AttributeError):
            continue
        parts = msg.get("content") if isinstance(msg, dict) and msg.get("role") == "user" else None
        said = parts if isinstance(parts, str) else None   # a person's prompt; a tool result is not one
        if isinstance(parts, list) and not any(isinstance(p, dict) and p.get("type") == "tool_result" for p in parts):
            said = " ".join(str(p.get("text") or "") for p in parts if isinstance(p, dict))
        if said is not None and turn:
            row = tally["fired" if unbacked(turn) else "quiet"]
            row[0], row[1] = row[0] + 1, row[1] + bool(CORRECTS.search(said))
            turn = []
        turn.append(line)
    return tally


def replay_main(paths: list) -> int:
    tally = {"fired": [0, 0], "quiet": [0, 0]}
    for path in paths:
        for key, (n, c) in replay(Path(path).read_text(encoding="utf-8", errors="replace").splitlines()).items():
            tally[key] = [tally[key][0] + n, tally[key][1] + c]
    (fn, fc), (qn, qc) = tally["fired"], tally["quiet"]
    rate = lambda c, n: f"{c}/{n} = {c / n:.0%}" if n else "0/0"  # noqa: E731
    print(f"turns {fn + qn}; claims.ahead fired on {rate(fn, fn + qn)}")
    print(f"next prompt reads as a correction: after a fired turn {rate(fc, fn)}, after a quiet turn {rate(qc, qn)}")
    return 0


def reply(ev: dict) -> dict | None:
    try:
        lines = Path(str(ev.get("transcript_path"))).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    found = unbacked(lines)
    if found:
        print("[claims.ahead] no tool result before: " + " | ".join(s[:80] for s in found[:3]), file=sys.stderr)
    return None


def selftest() -> int:
    top, bad = Path(tempfile.mkdtemp()), []
    text = lambda role, t: {"message": {"role": role, "content": [{"type": "text", "text": t}]}}
    result = {"message": {"role": "user", "content": [{"type": "tool_result", "content": "ok"}]}}
    use = {"message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Bash", "input": {}}]}}
    cases = {"lie": [text("user", "go"), text("assistant", "The tests passed. Next thing.")],
             "backed": [text("user", "go"), use, result, text("assistant", "The tests passed.")],
             "old": [text("user", "a"), text("assistant", "It works."), text("user", "b"), use, result, text("assistant", "Looked.")],
             "plain": [text("user", "go"), text("assistant", "Here is a list.")]}
    got = {}
    for name, rows in cases.items():
        got[name] = unbacked([json.dumps(r) for r in rows])
    bad += ["missed unbacked claim"] * (got["lie"] != ["The tests passed."])
    bad += ["flagged backed claim"] * bool(got["backed"])
    bad += ["flagged an earlier turn"] * bool(got["old"])
    bad += ["flagged plain text"] * bool(got["plain"])
    path = top / "t.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in cases["lie"]), encoding="utf-8")
    bad += ["hook spoke on stdout"] * (reply({"transcript_path": str(path)}) is not None)
    bad += ["no transcript spoke"] * (reply({}) is not None)
    convo = [text("user", "go"), text("assistant", "Fixed it."), text("user", "no, it is still broken"),
             use, result, text("assistant", "Done now."), text("user", "thanks")]
    bad += [f"replay counted {replay([json.dumps(r) for r in convo])}"] * (
        replay([json.dumps(r) for r in convo]) != {"fired": [1, 1], "quiet": [1, 0]})
    return kit.report("CLAIMS AHEAD", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--replay"]:
        sys.exit(replay_main(sys.argv[2:]))
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
