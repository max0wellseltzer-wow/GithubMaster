"""trim.agebin: a repeated tool output becomes a pointer whose size depends on how many turns ago it was first seen.

    PostToolUse hook, matcher Bash|Read|Grep:  python -S -B .claude/hooks/trim_agebin.py --hook   (tool output)
    UserPromptSubmit hook:                     python -S -B .claude/hooks/trim_agebin.py --hook   (turn count)
    python -S -B .claude/hooks/trim_agebin.py --selftest

The session's own table (hash of each output, the turn it was first seen) lives in the git folder, never tracked. A
repeat seen fewer than 5 turns ago is replaced by a one-line pointer that names the turn; a repeat 5 or more turns ago
by one short token. Age bins are 2, 4, 8 and 16 turns; each repeat is logged with its bin, so a later bench can read
the age distribution. Output under MIN bytes is never replaced (a pointer would save nothing). Silent otherwise.
Why: card 221 of breed batch 03, bred from trim.same (a repeat becomes a pointer) x telephoto-compression (geometric
age bins); the older the first copy, the more the child saves. Parents: trim.same, telephoto-compression.
Cost every session: one hook run per tool call (about 3 ms) and one per prompt; a table read and write. Measured: not
measured. Not checked here: whether the earlier copy is still in the context when the pointer is given.
"""

from __future__ import annotations

import hashlib
import sys
from bisect import bisect_right
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next((p for p in HERE.parents if p.name == "kits"), HERE))]   # beside it, or in the tree
import hookkit as kit  # noqa: E402

MIN, SHORT_AT, BINS, STATE = 400, 5, (2, 4, 8, 16), "scratch/agebin.json"


def age_bin(age: int) -> int:
    return bisect_right(BINS, age)


def agebin_pointer(first_turn: int, now: int, digest: str) -> str:
    age = now - first_turn
    if age < SHORT_AT:
        return f"[same output as turn {first_turn}, {age} turns ago, {digest}; bin {age_bin(age)}]"
    return f"[=t{first_turn}]"


def agebin_decide(table: dict, output: str, turn: int) -> tuple:
    """(table, pointer or None). The first sight of an output is stored and passes whole."""
    digest = hashlib.sha1(output.encode("utf-8")).hexdigest()[:8]
    seen = table.get(digest)
    if seen is None:
        if len(output.encode("utf-8")) >= MIN:
            table[digest] = turn
        return table, None
    return table, agebin_pointer(seen, turn, digest)


def reply(ev: dict):
    top = kit.root(ev)
    table = kit.load(top, STATE, {"turn": 0, "seen": {}})
    if ev.get("hook_event_name") == "UserPromptSubmit":
        table["turn"] = table.get("turn", 0) + 1
        kit.save(top, STATE, table)
        return None
    response = ev.get("tool_response")
    output = str(response.get("stdout") or "") if isinstance(response, dict) else str(response or "")
    seen, pointer = agebin_decide(table.get("seen", {}), output, table.get("turn", 0))
    table["seen"] = seen
    kit.save(top, STATE, table)
    return kit.replace(response if isinstance(response, dict) else {}, pointer) if pointer else None


def selftest() -> int:
    bad, big = [], "x" * 500
    table, pointer = agebin_decide({}, big, 1)
    bad += ["a first sight was replaced"] * (pointer is not None)
    table, pointer = agebin_decide(table, big, 3)
    bad += ["a repeat 2 turns old was not a one-line pointer"] * (pointer is None or "turn 1" not in pointer)
    table, pointer = agebin_decide(table, big, 9)
    bad += ["a repeat 8 turns old was not a short token"] * (pointer is None or pointer != "[=t1]")
    table, pointer = agebin_decide({}, "short", 1)
    _, pointer2 = agebin_decide({}, "short", 9)
    bad += ["an output under the minimum was stored"] * (pointer2 is not None)
    bad += ["the age bins are wrong"] * ([age_bin(a) for a in (1, 2, 4, 8, 16)] != [0, 1, 2, 3, 4])
    for item in bad:
        print("  " + item)
    print("trim.agebin FAILED" if bad else "trim.agebin OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
