"""An edit that would put a file back, a third time, into bytes it already held is refused once.

    PreToolUse and PostToolUse hook for Edit, Write and MultiEdit:  python -S -B .claude/hooks/loop_cycle.py
    python loop_cycle.py --selftest

Cycle detection (Floyd's tortoise and hare finds a loop in a linked list by noticing a state reached twice): a
program that returns to a state it was in, with nothing else changed, will take the same steps again. A session
does it with a file: version A fails one test, version B fails another, and it writes A, B, A, B until its context
is spent. No turn in the loop looks wrong on its own; only the repeat does, and a hash sees a repeat for free.

This hook keeps, per session, how many times each file has held each content (a hash, never the content). Before an
edit it works out what the file would hold afterwards (Write: the new content; Edit and MultiEdit: the replacements
made on the file as it is). If the file already held exactly that twice, the edit is refused once and the session is
told it is going in a circle. The same edit sent again goes through, and that content is never refused again in the
session: a refusal is a question, not a wall. A first return is never refused: undoing one experiment is A, B, A.
Changes made between edits by anything else (a formatter, a shell command) are counted when the next edit arrives.
Line endings are ignored. Not caught: a loop over two files where neither returns to its own bytes, and a loop whose
versions differ by one character each round.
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

HELD = 2                                                   # times a file may have held the same bytes before a return is refused
HOME = Path(tempfile.gettempdir()) / "ghm-loop-cycle"
OWNER = os.environ.get("GHM_OWNER") or "the owner"


def mark(text: str) -> str:
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8", "replace")).hexdigest()[:20]


def after(tool: str, ask: dict, text: str) -> str | None:
    """What the file would hold once this edit is made, or None when the edit cannot be made as asked."""
    if tool == "Write":
        return ask.get("content") if isinstance(ask.get("content"), str) else None
    for edit in (ask.get("edits") or []) if tool == "MultiEdit" else [ask]:
        old, new = edit.get("old_string"), edit.get("new_string")
        if not isinstance(old, str) or not isinstance(new, str) or not old or old not in text:
            return None
        text = text.replace(old, new) if edit.get("replace_all") else text.replace(old, new, 1)
    return text


def reply(told: dict, home: Path = HOME) -> dict | None:
    event, tool, ask = told.get("hook_event_name"), told.get("tool_name"), told.get("tool_input") or {}
    if tool not in ("Edit", "Write", "MultiEdit") or event not in ("PreToolUse", "PostToolUse") or not ask.get("file_path"):
        return None
    file = Path(str(ask["file_path"]))
    state = home / (re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("session_id") or ""))[:80] or "none")
    try:
        files = json.loads(state.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        files = {}
    try:
        text = file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        text = ""
    now, key = mark(text), os.path.normcase(os.path.abspath(file))
    entry = files.setdefault(key, {"held": {}, "now": "", "asked": []})
    if entry["now"] != now:                                  # the file changed since it was last looked at: one more state held
        entry["held"][now] = entry["held"].get(now, 0) + 1
        entry["now"] = now
    answer, then = None, after(tool, ask, text) if event == "PreToolUse" else None
    if then is not None and mark(then) != now and entry["held"].get(mark(then), 0) >= HELD and mark(then) not in entry["asked"]:
        entry["asked"].append(mark(then))
        answer = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason":
                  f"REFUSED once by loop.cycle: this edit would give {file.name} exactly the content it has already held "
                  f"{entry['held'][mark(then)]} times in this session. You are going in a circle: each version undoes the "
                  f"other. Stop and say what each version fixes and what it breaks; if no third way is in sight, tell "
                  f"{OWNER} that. If going back is right, send the same edit again: it goes through."}}
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps(files), encoding="utf-8")
    return answer


def _dict(event):
    return event if isinstance(event, dict) else {}


def selftest() -> int:
    bad, home = [], Path(tempfile.mkdtemp())
    file = home / "work" / "a.py"
    file.parent.mkdir()
    a, b, c = "def f():\n    return 1\n", "def f():\n    return 2\n", "def f():\n    return 3\n"
    def put(content, tool="Write", session="s1", path=file, **ask):
        """One edit as Claude Code makes it: asked before, made unless refused, told after. True when it was refused."""
        told = {"session_id": session, "tool_name": tool, "tool_input": {"file_path": str(path), **(ask or {"content": content})}}
        if reply({"hook_event_name": "PreToolUse", **told}, home):
            return True
        path.write_text(content, encoding="utf-8", newline="")
        reply({"hook_event_name": "PostToolUse", **told}, home)
        return False
    file.write_text(a, encoding="utf-8")
    bad += ["a first change was refused"] * put(b)
    bad += ["a first return (undoing one experiment) was refused"] * put(a)
    bad += ["a second visit to the other version was refused"] * put(b)
    bad += ["a third time in the same bytes was let through"] * (not put(a))
    told = reply({"hook_event_name": "PreToolUse", "session_id": "s9", "tool_name": "Write", "tool_input": {"file_path": str(file), "content": b}}, home)
    bad += ["a session that never saw the file was refused"] * (told is not None)
    bad += ["the same edit sent again was refused again"] * put(a)
    bad += ["the other version, held twice too, was not asked about"] * (not put(b))
    bad += ["content already asked about was refused later"] * (put(b) or put(c) or put(a) or put(b))
    file.write_text(a, encoding="utf-8")
    reply({"hook_event_name": "PostToolUse", "session_id": "s2", "tool_name": "Write", "tool_input": {"file_path": str(file)}}, home)
    edit = lambda old, new, text, **more: put(text, "Edit", "s2", old_string=old, new_string=new, **more)      # noqa: E731
    bad += ["an Edit was refused on its way out"] * (edit("return 1", "return 2", b) or edit("return 2", "return 1", a)
                                                       or edit("return 1", "return 2", b))
    bad += ["an Edit back into bytes held twice was let through"] * (not edit("return 2", "return 1", a))
    bad += ["an Edit whose old text is not in the file was refused"] * edit("return 9", "return 1", b)
    other = file.with_name("b.py")
    other.write_text(a, encoding="utf-8")
    bad += ["another file with the same content was refused"] * (put(b, session="s2", path=other) or put(a, session="s2", path=other))
    multi = lambda text, *pairs: put(text, "MultiEdit", "s3", edits=[{"old_string": o, "new_string": n} for o, n in pairs])   # noqa: E731
    file.write_text(a, encoding="utf-8")
    bad += ["a MultiEdit was refused on its way out"] * (multi(b, ("return 1", "return 9"), ("return 9", "return 2"))
                                                          or multi(a, ("return 2", "return 1")) or multi(b, ("return 1", "return 2")))
    bad += ["a MultiEdit back into bytes held twice was let through"] * (not multi(a, ("f()", "g()"), ("g()", "f()"), ("return 2", "return 1")))
    file.write_text(c, encoding="utf-8")                     # a formatter or a shell command, between edits
    put(a, session="s4"), file.write_text(c, encoding="utf-8"), put(a, session="s4"), file.write_text(c, encoding="utf-8")
    bad += ["a loop closed by a change made outside the editing tools was not seen"] * (not put(a, session="s4"))
    put(a.replace("\n", "\r\n"), session="s5"), put(b, session="s5"), put(a, session="s5"), put(b, session="s5")
    bad += ["line endings hid a return"] * (not put(a, session="s5"))
    bad += ["another tool was answered"] * (reply({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "x"}}, home) is not None)
    for item in bad:
        print("  " + item)
    print("LOOP CYCLE FAILED" if bad else "LOOP CYCLE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        answer = reply(json.loads(sys.stdin.read() or "{}"))
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # whatever went wrong, the edit is not refused for it
        pass
    sys.exit(0)
