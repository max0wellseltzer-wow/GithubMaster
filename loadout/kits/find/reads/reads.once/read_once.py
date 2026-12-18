"""A file read again, unchanged, in the same context costs a line, not the file.

    PostToolUse hook for Read, and SessionStart / PreCompact:  python -S -B .claude/hooks/read_once.py
    python read_once.py --selftest

Claude Code gives a repeated Read the whole file again (probed 2026-11-23), and every byte that enters the context
is written to the prompt cache once and read back on every later turn. This hook keeps, per session and per agent,
the hash of what each Read returned for one (file, offset, limit). When the same read returns the same bytes, the
session is given one line instead: the content is already in its context. A changed file, another offset or limit,
an image or a notebook pass through untouched. A compaction or a /clear removes the earlier copy from the context,
so SessionStart (compact, clear) and PreCompact forget the session's reads. The line always says how to get the
bytes anyway (read with offset 1), so a context that lost them costs one call, never a wrong answer.
State: one small JSON per session in the system temp folder; nothing is written in the repo. Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

MIN = 400                                              # bytes: under this the line saves nothing
HOME = Path(tempfile.gettempdir()) / "ghm-read-once"


def ledger(session: str) -> Path:
    return HOME / (re.sub(r"[^A-Za-z0-9_-]", "", session)[:80] or "none")


def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def reply(told: dict, home: Path = HOME) -> dict | None:
    global HOME
    HOME = home
    event = told.get("hook_event_name")
    session = str(told.get("session_id") or "")
    if event in ("PreCompact", "SessionStart"):
        if event == "PreCompact" or told.get("source") in ("compact", "clear"):
            ledger(session).unlink(missing_ok=True)
        return None
    out, ask = told.get("tool_response"), told.get("tool_input") or {}
    if told.get("tool_name") != "Read" or not isinstance(out, dict) or out.get("type") != "text":
        return None
    file = out.get("file")
    if not isinstance(file, dict) or not isinstance(file.get("content"), str):
        return None
    text = file["content"]
    key = json.dumps([str(told.get("agent_id") or ""), os.path.normcase(str(file.get("filePath") or ask.get("file_path"))),
                      ask.get("offset"), ask.get("limit")])
    digest = hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:20]
    path = ledger(session)
    seen = load(path)
    before = seen.get(key)
    seen[key] = {"sha": digest, "n": (before or {}).get("n", 0) + 1}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(seen), encoding="utf-8")
    if not before or before["sha"] != digest or len(text.encode("utf-8", "replace")) < MIN:
        return None
    note = (f"[read.once: unchanged since you last read it in this context ({file.get('numLines', '?')} lines, the same "
            f"bytes); use that copy. If it is not in your context, Read it again with offset 1.]")
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                   "updatedToolOutput": {**out, "file": {**file, "content": note}}}}


def selftest() -> int:
    bad, home = [], Path(tempfile.mkdtemp())
    def read(content, session="s1", agent=None, offset=None, path="C:/r/a.py"):
        told = {"hook_event_name": "PostToolUse", "session_id": session, "tool_name": "Read",
                "tool_input": {"file_path": path, **({"offset": offset} if offset else {})},
                "tool_response": {"type": "text", "file": {"filePath": path, "content": content, "numLines": 9}}}
        if agent:
            told["agent_id"] = agent
        return reply(told, home)
    body, other = "x = 1\n" * 200, "y = 2\n" * 200
    bad += ["a first read was changed"] * (read(body) is not None)
    second = read(body)
    bad += ["an unchanged second read was passed whole"] * (second is None)
    shown = (second or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("file", {})
    bad += ["the line does not say how to get the bytes"] * ("offset 1" not in shown.get("content", ""))
    bad += ["the file's other fields were lost"] * (shown.get("numLines") != 9 or shown.get("filePath") != "C:/r/a.py")
    bad += ["a changed file was replaced"] * (read(other) is not None)
    bad += ["another offset was replaced"] * (read(other, offset=1) is not None)
    bad += ["a subagent was given the parent's copy"] * (read(other, agent="sub1") is not None)
    bad += ["another session was given this one's copy"] * (read(other, session="s2") is not None)
    bad += ["a short file was replaced"] * (read("ok\n") is not None or read("ok\n") is not None)
    reply({"hook_event_name": "SessionStart", "session_id": "s1", "source": "compact"}, home)
    bad += ["after a compaction the copy was still assumed"] * (read(other) is not None)
    read(other)
    reply({"hook_event_name": "SessionStart", "session_id": "s1", "source": "resume"}, home)
    bad += ["a resume forgot the reads"] * (read(other) is None)
    reply({"hook_event_name": "PreCompact", "session_id": "s1"}, home)
    bad += ["PreCompact did not forget"] * (read(other) is not None)
    bad += ["an image was touched"] * (reply({"hook_event_name": "PostToolUse", "session_id": "s1", "tool_name": "Read",
                                              "tool_response": {"type": "image", "file": {}}}, home) is not None)
    for item in bad:
        print("  " + item)
    print("READ ONCE FAILED" if bad else "READ ONCE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        event = json.loads(sys.stdin.read() or "{}")
        answer = reply(event if isinstance(event, dict) else {})
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the session keeps the real output
        pass
    sys.exit(0)
