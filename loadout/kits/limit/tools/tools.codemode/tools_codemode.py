"""tools.codemode: after N like tool calls in a row, say once "write one script".

    PostToolUse hook:  python -S -B .claude/hooks/tools_codemode.py --hook
    python tools_codemode.py --selftest

"Like" is the same tool name. N is GHM_CODEMODE_N, default 8. A different tool resets the run. It speaks at most
once a session (state in the git folder: codemode.json, never tracked) and is silent otherwise.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NAME = "codemode.json"


def limit() -> int:
    value = os.environ.get("GHM_CODEMODE_N", "")
    return int(value) if value.isascii() and value.isdigit() and int(value) > 1 else 8


def reply(ev: dict) -> dict | None:
    tool, sid = str(ev.get("tool_name") or ""), str(ev.get("session_id") or "")
    if ev.get("hook_event_name") != "PostToolUse" or not tool:
        return None
    top = kit.root(ev)
    state = kit.load(top, NAME)
    if state.get("sid") != sid:
        state = {"sid": sid, "tool": "", "run": 0, "said": False}
    state["run"] = state["run"] + 1 if state["tool"] == tool else 1
    state["tool"] = tool
    speak = state["run"] >= limit() and not state["said"]
    state["said"] = state["said"] or speak
    kit.save(top, NAME, state)
    if not speak:
        return None
    return kit.context("PostToolUse", f"[codemode] {state['run']} {tool} calls in a row: write one script that does "
                                      f"the rest in a single call.")


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda tool, sid="s1": {"hook_event_name": "PostToolUse", "cwd": str(top), "tool_name": tool, "session_id": sid}
    bad = []
    for n in range(7):
        bad += [f"spoke early at call {n + 1}"] * (reply(ev("Edit")) is not None)
    bad += ["silent at call 8"] * (reply(ev("Edit")) is None)
    bad += ["spoke twice in one session"] * any(reply(ev("Edit")) is not None for _ in range(12))
    for _ in range(7):
        reply(ev("Read", "s2"))
    reply(ev("Edit", "s2"))
    bad += ["a run broken by another tool still spoke"] * any(reply(ev("Read", "s2")) is not None for _ in range(6))
    bad += ["a new session did not speak at 8"] * (not any(reply(ev("Grep", "s3")) for _ in range(8)))
    return kit.report("tools.codemode", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
