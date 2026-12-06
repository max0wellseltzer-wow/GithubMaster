"""route.reader: past N distinct files read in a task, tell the lead once to hand the rest to a helper.

    PostToolUse hook:  python -S -B .claude/hooks/route_reader.py --hook
    python route_reader.py --selftest

Counts the distinct files a session has read: Read's file_path, and the paths after cat, head or tail in a shell
command. N is GHM_READER_N, default 12. Past N it says once a session: hand the rest of the reading to a haiku
helper through fractal_helper.py (brief, then fold) and read one card back. State: reader.json in the git folder
(never tracked). Silent below N and after it has spoken.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NAME = "reader.json"
CAT = re.compile(r"(?:^|[;&|]\s*)(?:cat|head|tail)\s+(?:-\S+\s+)*([^\s;&|<>]+)")


def reader_limit() -> int:
    value = os.environ.get("GHM_READER_N", "")
    return int(value) if value.isascii() and value.isdigit() and int(value) > 0 else 12


def reader_files(ev: dict) -> list[str]:
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    if ev.get("tool_name") == "Read":
        return [str(ask.get("file_path"))] if ask.get("file_path") else []
    if ev.get("tool_name") == "Bash":
        return [p for p in CAT.findall(kit.command(ev)) if not p.startswith("-")]
    return []


def reply(ev: dict) -> dict | None:
    files = reader_files(ev) if ev.get("hook_event_name") == "PostToolUse" else []
    if not files:
        return None
    top, sid = kit.root(ev), str(ev.get("session_id") or "")
    state = kit.load(top, NAME)
    if state.get("sid") != sid:
        state = {"sid": sid, "files": [], "said": False}
    state["files"] = sorted(set(state["files"]) | set(files))
    speak = len(state["files"]) > reader_limit() and not state["said"]
    state["said"] = state["said"] or speak
    kit.save(top, NAME, state)
    if not speak:
        return None
    return kit.context("PostToolUse", f"[reader] {len(state['files'])} distinct files read this task. Hand the rest of "
                                      f"the reading to a haiku helper: python fractal_helper.py brief <card id> \"<task>\", "
                                      f"start the printed line, then `fractal_helper.py fold <report>` and read that one card.")


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda tool, sid="s1", **ask: {"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": sid, "tool_name": tool,
                                        "tool_input": ask}
    bad = []
    for n in range(12):
        bad += [f"spoke at file {n + 1}"] * (reply(ev("Read", file_path=f"/r/f{n}.py")) is not None)
    bad += ["repeat read counted as new"] * (reply(ev("Read", file_path="/r/f0.py")) is not None)
    bad += ["13th distinct file silent"] * (reply(ev("Bash", command="cat /r/f12.py | head")) is None)
    bad += ["spoke twice"] * (reply(ev("Read", file_path="/r/f13.py")) is not None)
    bad += ["spoke on a non-read tool"] * (reply(ev("Edit", "s2", file_path="/r/x.py")) is not None)
    bad += ["grep counted as a read"] * (reply(ev("Bash", "s2", command="ls /r")) is not None)
    return kit.report("route.reader", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
