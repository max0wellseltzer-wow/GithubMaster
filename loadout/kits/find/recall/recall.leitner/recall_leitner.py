"""recall.leitner: a memory note moves up a box when the call right after reading it succeeds, down when it fails.

    PostToolUse and PostToolUseFailure hook, every tool:   python -S -B .claude/hooks/recall_leitner.py --hook
    python -S -B .claude/hooks/recall_leitner.py --selftest

A Read of a memory note (a .md under a memory/ folder) marks the note pending. The next tool call settles it: a
call that succeeded promotes the note one box, a call that failed demotes it one box: Claude Code tells a failed
call as PostToolUseFailure, not PostToolUse (is_error or error set in a response also counts). Boxes
run 0 to 4 and never go below 0 or above 4. Boxes are kept in leitner.json in the git folder, never tracked. A
move is said to the session as one line of context; otherwise the hook is silent.
Why: card 218 of breed batch 03, bred from memory.tiers (tiers move by how often a note is cited) and a
spaced-repetition scheme; Leitner boxes move by success, so one noisy citation moves a note less. Parents:
memory.tiers, spaced-repetition (Leitner boxes).
Cost every session: 0 at start; one hook run per tool call, a state read and write only on a memory read or a
pending settle. Measured: not measured. The card's floor (top box at or under 20 notes) is not enforced here.
"""

from __future__ import annotations

import sys

from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next((p for p in HERE.parents if p.name == "kits"), HERE))]   # beside it, or in the source tree
import hookkit as kit  # noqa: E402

TOP, STATE = 4, "leitner.json"


def is_note(path: str) -> bool:
    return "/memory/" in path and path.endswith(".md")


def failed_call(response) -> bool:
    if isinstance(response, dict):
        return bool(response.get("is_error") or response.get("error"))
    return str(response or "").lower().startswith("error")


def leitner_move(state: dict, ev: dict) -> tuple:
    """(state, message). The message is "" when no note moved on this call."""
    ask = ev.get("tool_input") or {}
    path = str(ask.get("file_path") or "").replace("\\", "/") if isinstance(ask, dict) else ""
    message = ""
    pending = state.get("pending")
    if pending:
        boxes = state.setdefault("boxes", {})
        failed = ev.get("hook_event_name") == "PostToolUseFailure" or failed_call(ev.get("tool_response"))
        boxes[pending] = max(0, boxes.get(pending, 0) - 1) if failed else min(TOP, boxes.get(pending, 0) + 1)
        message = f"leitner: {pending} now box {boxes[pending]} ({'down' if failed else 'up'})"
        state["pending"] = None
    if ev.get("tool_name") == "Read" and is_note(path):
        state["pending"] = path
    return state, message


def reply(ev: dict):
    top = kit.root(ev)
    state, message = leitner_move(kit.load(top, STATE, {}), ev)
    kit.save(top, STATE, state)
    return kit.context(str(ev.get("hook_event_name") or "PostToolUse"), message) if message else None


def selftest() -> int:
    bad = []
    read = {"tool_name": "Read", "tool_input": {"file_path": "/repo/memory/tiers.md"}}
    ok = {"tool_name": "Bash", "tool_response": {"stdout": "ok"}}
    fail = {"tool_name": "Bash", "tool_response": {"is_error": True}}
    state, _ = leitner_move({}, read)
    state, message = leitner_move(state, ok)
    bad += ["a note read before a good call did not move up"] * (state["boxes"].get("/repo/memory/tiers.md") != 1)
    state, message = leitner_move({"boxes": {"/repo/memory/tiers.md": 2}, "pending": "/repo/memory/tiers.md"}, fail)
    bad += ["a note whose next call failed did not move down"] * (state["boxes"]["/repo/memory/tiers.md"] != 1)
    bad += ["the move was not said"] * ("down" not in message)
    quiet_state, quiet_message = leitner_move({}, {"tool_name": "Read", "tool_input": {"file_path": "/repo/src/a.py"}})
    bad += ["a read of a source file was tracked"] * (quiet_state != {} or quiet_message != "")
    capped, _ = leitner_move({"boxes": {"/repo/memory/x.md": TOP}, "pending": "/repo/memory/x.md"}, ok)
    bad += ["a note went above the top box"] * (capped["boxes"]["/repo/memory/x.md"] != TOP)
    # Claude Code tells a failed call as PostToolUseFailure (an "error", no tool_response), not as PostToolUse
    hurt, _ = leitner_move({"boxes": {"/repo/memory/y.md": 2}, "pending": "/repo/memory/y.md"},
                           {"hook_event_name": "PostToolUseFailure", "tool_name": "Bash", "error": "Exit code 1"})
    bad += ["a note whose next call failed (PostToolUseFailure) did not move down"] * (hurt["boxes"]["/repo/memory/y.md"] != 1)
    for item in bad:
        print("  " + item)
    print("recall.leitner FAILED" if bad else "recall.leitner OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
