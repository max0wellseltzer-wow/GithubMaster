"""claims.ahead: Flags outcome claims made before any tool result in the turn.

    Stop hook:  python -S -B .claude/hooks/claims_ahead.py --hook     one line to stderr naming unbacked sentences
    python claims_ahead.py --selftest

Card 101, bred from `ledger.cite` x `one-ahead-claims` (crossover). Reads the last turn of the transcript (the lines
after the last user prompt), splits each assistant text into sentences, and names every sentence with an outcome word
(passed, fixed, works, built, done) that has no tool result earlier in the same turn. Never blocks; silent otherwise.
Why: cite checks a claim has a source; this checks the source came first.
Cost every session: one hook run a turn, no bytes at start. Measured: not measured.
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
    turn, msgs = [], []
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
    return kit.report("CLAIMS AHEAD", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
