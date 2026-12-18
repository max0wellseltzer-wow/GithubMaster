"""route.reader: past N distinct files read in a task, tell the lead once to hand the rest to a helper.

    PostToolUse hook:  python -S -B .claude/hooks/route_reader.py --hook
    python route_reader.py --selftest

Counts the distinct files a session has read: Read's file_path, and the paths after cat, head or tail in a shell
command. N is GHM_READER_N, default 12. Past N it says once a session: hand the rest of the reading to a haiku
helper through fractal_helper.py (brief, then fold) and read one card back. State: reader.json in the git folder
(never tracked). Silent below N and after it has spoken.
Carries the "already read" note from route.readonce (folded 2026-12-18): on PreToolUse (Task), files the brief names that this
session already read (from reader.json, not the transcript) are listed in one line added to the brief through
updatedInput. That makes reader a Task-prompt rewriter; see route's README, one prompt rewriter per stack.
Cost: one more hook run per spawn.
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


NOTE = "[route.reader] already read this session by the lead, no need to re-read: "


def already_read(ev: dict) -> dict | None:
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    if not isinstance(ask.get("prompt"), str):
        return None
    state = kit.load(kit.root(ev), NAME)
    if state.get("sid") != str(ev.get("session_id") or ""):
        return None
    cwd, named = Path(ev.get("cwd") or os.getcwd()).resolve(), []
    seen = {str((cwd / f).resolve()) for f in state.get("files", [])}    # from the same folder as the brief's words
                                                                         # (Windows: a path with no drive takes cwd's)
    for word in ask["prompt"].split():
        token = word.strip("`'\"(),:;[]")
        found = str((cwd / token).resolve()) if "/" in token or "." in token else ""
        if found in seen and found not in named:
            named.append(found)
    if not named:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "updatedInput": {**ask, "prompt": ask["prompt"] + "\n\n" + NOTE + ", ".join(named)}}}


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") == "PreToolUse" and ev.get("tool_name") == "Task":
        return already_read(ev)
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
    task = lambda prompt: {"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": "s1", "tool_name": "Task",
                           "tool_input": {"prompt": prompt, "description": "d"}}
    said = reply(task("Check /r/f0.py and /r/zzz.py."))
    text = said["hookSpecificOutput"]["updatedInput"]["prompt"] if said else ""
    bad += ["an already-read file was not named in the brief"] * (NOTE not in text or str((top / "/r/f0.py").resolve())
                                                                    not in text.split(NOTE)[-1])
    bad += ["a file not read was named"] * ("/r/zzz.py" in text.split(NOTE)[-1])
    bad += ["spoke about a brief naming no read file"] * (reply(task("Check /r/zzz.py.")) is not None)
    # Two prompt rewriters on one Task event: each is handed the ORIGINAL prompt and the host keeps one answer, so one
    # rewrite is lost. Shown here with a second writer (as route.pastecap's abs mode) that makes a path absolute.
    original = "Check /r/f0.py in src/a.py"
    mine = reply(task(original))["hookSpecificOutput"]["updatedInput"]["prompt"]
    other = original.replace("src/a.py", str(top / "src" / "a.py"))     # what the other writer answers from the same original
    bad += ["the two rewriters' outputs were not independent"] * (NOTE not in mine or NOTE in other or str(top) in mine)
    return kit.report("route.reader", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
