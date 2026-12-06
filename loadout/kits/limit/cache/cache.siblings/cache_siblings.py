"""cache.siblings: Counts how many of the last 10 subagent briefs open with the same first 2 KB, and prints that share.

    PreToolUse (Task) hook:  python -S -B .claude/hooks/cache_siblings.py --hook     records each brief's opening, says nothing
    python -S -B .claude/hooks/cache_siblings.py --share                             the share of the last 10 that match
    python cache_siblings.py --selftest

Card 157, bred from trie-search x broadcast-spawn (pollination: parallel subagent briefs that share their first bytes
can send the shared part first, so it is cached once). The record is the last 50 sha256 prefixes of each Task prompt's
first 2048 bytes, kept in the git folder through hookkit's load/save, never in tracked files. Silent on every call.
Floor: briefs pass through unchanged (0 bytes). Cost every session: 0 at start; one hook run per spawn.
Builds the core only: the share is the largest group of identical openings among the last 10 briefs; it does not
measure a shared prefix length and does not rewrite any brief. Measured: not measured.
"""

from __future__ import annotations

import hashlib
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NAME = "cache-siblings.json"
KEEP, LAST, HEAD = 50, 10, 2048


def opening(prompt: str) -> str:
    return hashlib.sha256(prompt.encode("utf-8")[:HEAD]).hexdigest()[:12]


def share(hashes: list) -> float:
    last = hashes[-LAST:]
    return Counter(last).most_common(1)[0][1] / len(last) if last else 0.0


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse" or ev.get("tool_name") != "Task":
        return None
    ask = ev.get("tool_input")
    text = str(ask.get("prompt") or "") if isinstance(ask, dict) else ""
    if not text:
        return None
    top = kit.root(ev)
    rows = kit.load(top, NAME, [])
    rows = (rows if isinstance(rows, list) else []) + [opening(text)]
    kit.save(top, NAME, rows[-KEEP:])
    return None


def show() -> int:
    rows = kit.load(kit.root({}), NAME, [])
    rows = rows if isinstance(rows, list) else []
    print(f"{share(rows):.0%} of the last {min(len(rows), LAST)} briefs open the same way")
    return 0


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda text, tool="Task": {"hook_event_name": "PreToolUse", "tool_name": tool,
                                    "tool_input": {"prompt": text}, "cwd": str(top)}
    bad = []
    same = "Shared opening text. " * 200                      # over 2 KB, so the part after it cannot matter
    for i in range(3):
        bad += ["a Task brief answered"] * (reply(ev(same + f"part {i}")) is not None)
    bad += ["a different brief answered"] * (reply(ev("a different brief")) is not None)
    rows = kit.load(top, NAME, [])
    bad += [f"spawns recorded {len(rows)}, not 4"] * (len(rows) != 4)
    bad += ["3 of 4 same openings is not a 75% share"] * (abs(share(rows) - 0.75) > 1e-9)
    bad += ["a Bash call was recorded"] * (reply(ev("ls", "Bash")) is not None or len(kit.load(top, NAME, [])) != 4)
    bad += ["an empty brief was recorded"] * (reply(ev("")) is not None or len(kit.load(top, NAME, [])) != 4)
    bad += ["no briefs is not a 0% share"] * (share([]) != 0.0)
    bad += ["two different openings counted as shared"] * (share([opening("x"), opening("y")]) != 0.5)
    return kit.report("cache.siblings", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--share"]:
        sys.exit(show())
    kit.run(reply)
