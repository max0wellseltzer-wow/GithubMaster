"""edit.near's late half: an Edit that Claude Code itself turned away gets the file's own text back right after the error.

    PostToolBatch hook:  python -S -B .claude/hooks/edit_late.py --hook
    python edit_late.py --selftest

Claude Code 2.1.358 finds an old_string missing before it calls any PreToolUse or PostToolUseFailure hook (live case edit.near,
2026-12-31: neither ran), so edit_near.py never saw the one call it was built for. PostToolBatch sees every call of a turn,
its answer with it: each Edit answered "String to replace not found" is put to edit_near.reply as if it had not run yet.
Cost: 0 bytes at start; one python -S run per turn with tool calls; tokens only after a failed Edit. Standard library only.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import edit_near  # noqa: E402
import hookkit as kit  # noqa: E402

MISSED = "String to replace not found"     # Claude Code's own words


def reply(ev: dict) -> dict | None:
    calls = ev.get("tool_calls") if ev.get("hook_event_name") == "PostToolBatch" else None
    said = [edit_near.reply({**ev, "hook_event_name": "PreToolUse", "tool_name": c.get("tool_name"), "tool_input": c.get("tool_input")})
            for c in (calls if isinstance(calls, list) else [])
            if isinstance(c, dict) and c.get("tool_name") in ("Edit", "MultiEdit") and MISSED in str(c.get("tool_response"))]
    text = "\n".join(x["hookSpecificOutput"]["permissionDecisionReason"] for x in said if x)
    return kit.context("PostToolBatch", text) if text else None


def selftest() -> int:
    top, bad = kit.sandbox(), []
    (top / "a.py").write_text("def area(width, height):\n    return width * height\n", encoding="utf-8")
    ask = lambda said, old: reply({"hook_event_name": "PostToolBatch", "cwd": str(top), "tool_calls": [  # noqa: E731
        {"tool_name": "Read", "tool_input": {"file_path": "a.py"}, "tool_response": "x"},
        {"tool_name": "Edit", "tool_input": {"file_path": "a.py", "old_string": old, "new_string": "x"}, "tool_response": said}]})
    miss, near = f"<tool_use_error>{MISSED} in file.</tool_use_error>", "def area(width, height):\n  return width * height"
    got = (ask(miss, near) or {}).get("hookSpecificOutput", {})
    bad += [f"a failed Edit was not answered with the file's text: {got}"] * ("    return width * height" not in got.get("additionalContext", ""))
    bad += ["an Edit that landed was answered"] * (ask("The file has been updated", near) is not None)
    bad += ["a miss with nothing near was answered"] * (ask(miss, "no such words anywhere in it") is not None)
    for odd in ({}, {"hook_event_name": "PostToolBatch"}, {"hook_event_name": "PostToolBatch", "tool_calls": ["x", {}]}):
        bad += [f"spoke on {odd}"] * (reply(odd) is not None)
    return kit.report("edit.late", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
