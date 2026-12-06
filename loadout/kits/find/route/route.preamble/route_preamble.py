"""route.preamble: Puts the session's rules block once, at the top of each subagent brief that lacks it.

    PreToolUse (Task) hook:  python -S -B .claude/hooks/route_preamble.py --hook     adds the block through updatedInput
    python -S -B .claude/hooks/route_preamble.py --selftest

Card 163, bred from subagents.lean x subagent-preamble (grafting: lean trims what a worker gets; the preamble adds the
session's rules once, in one fixed block, so no brief repeats them). The block is read from preamble.txt beside this
script, cut to 600 bytes, and marked with a line "<!-- route-preamble -->" so a brief is never given it twice. Silent when
the file is missing or empty, for any other tool, and for a brief that already has the marker.
Floor: right answers on the wide task no worse; at most 600 bytes added per spawn.
Builds the core only: the block is whatever preamble.txt says; the shipped file is one generic line, to be replaced by
the owner's own rules. Cost every session: one hook run per spawn; at most 600 bytes added per spawn. Measured: not measured.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MARK = "<!-- route-preamble -->"
CAP = 600


def cut(raw: str) -> str:
    return raw.encode("utf-8")[:CAP].decode("utf-8", errors="ignore").strip()


def preamble_block() -> str:
    try:
        return cut((HERE / "preamble.txt").read_text(encoding="utf-8"))
    except OSError:
        return ""


def answer(ev: dict, block: str) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse" or ev.get("tool_name") != "Task" or not block:
        return None
    ask = ev.get("tool_input")
    if not isinstance(ask, dict) or MARK in str(ask.get("prompt") or ""):
        return None
    prompt = f"{MARK}\n{block}\n\n{ask.get('prompt') or ''}"
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                   "updatedInput": {**ask, "prompt": prompt}}}


def reply(ev: dict) -> dict | None:
    return answer(ev, preamble_block())


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda text, tool="Task": {"hook_event_name": "PreToolUse", "tool_name": tool,
                                    "tool_input": {"prompt": text}, "cwd": str(top)}
    bad = []
    got = answer(ev("Find the bug."), "RULE ONE")
    new = (got or {}).get("hookSpecificOutput", {}).get("updatedInput", {}).get("prompt", "")
    bad += ["a brief without the block was not given it"] * (got is None)
    bad += ["the brief text was lost"] * (not new.endswith("Find the bug."))
    bad += ["the block is not at the top"] * (not new.startswith(MARK + "\nRULE ONE"))
    again = answer(ev(new), "RULE ONE")
    bad += ["a brief with the marker was given the block twice"] * (again is not None)
    bad += ["a Bash call was given the block"] * (answer(ev("ls", "Bash"), "RULE ONE") is not None)
    bad += ["an empty block was added"] * (answer(ev("Find the bug."), "") is not None)
    bad += ["the block was not capped at 600 bytes"] * (len(cut("y" * 2000).encode("utf-8")) != CAP)
    return kit.report("route.preamble", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
