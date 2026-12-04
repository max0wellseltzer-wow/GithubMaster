"""lift.todo: blocks a Stop while the changed lines still hold TODO, a bare pass body or NotImplementedError.

    Stop hook:  python -S -B .claude/hooks/lift_todo.py --hook
    python lift_todo.py --selftest

Why: card 298, bred from lift.spark x falsifier-view (heterosis). A session calls work finished while a stub is still
in the diff. The hook reads `git diff -U0 HEAD`, looks at added lines only, and blocks once per session with file:line.
A `pass` counts only when the line above it in the file opens a def or class body, so `except ...: pass` is legal.
Cost every session: one git diff at Stop; 0 bytes when the diff is clean. State: one flag in the git folder.
Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

# breedGHM: TODO is this piece's subject (it finds them), so the word is no gap here
STUB = re.compile(r"\bTODO\b|\bNotImplementedError\b")
OPENER = re.compile(r"^\s*(def|class)\s.*:\s*$")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)")
STATE = "lift-todo.json"


def stubs_in(top: Path, diff: str) -> list[str]:
    """file:line for each added line that is a stub, numbered in the new file."""
    found, path, number = [], "", 0
    for raw in diff.splitlines():
        if raw.startswith("+++ "):
            path = raw[6:] if raw.startswith("+++ b/") else ""
        elif HUNK.match(raw):
            number = int(HUNK.match(raw).group(1))
        elif raw.startswith("+") and path:
            line = raw[1:]
            if STUB.search(line) or line.strip() == "pass" and opens_body(top / path, number):
                found.append(f"{path}:{number}")
            number += 1
    return found


def opens_body(source: Path, number: int) -> bool:
    """True when the line above line `number` in the file is a def or class header."""
    try:
        lines = source.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return False
    return number >= 2 and bool(OPENER.match(lines[number - 2]))


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop":
        return None
    top = kit.root(ev)
    session = str(ev.get("session_id") or "none")
    if kit.load(top, STATE).get("blocked") == session:
        return None
    found = stubs_in(top, kit.git(top, "diff", "-U0", "HEAD"))
    if not found:
        return None
    kit.save(top, STATE, {"blocked": session})
    return kit.block("lift.todo: stubs in the changed lines: " + ", ".join(found[:10])
                     + ". Finish them, or say why they stay.")


def selftest() -> int:
    top = kit.sandbox()
    stop = {"hook_event_name": "Stop", "cwd": str(top), "session_id": "s1"}

    def stage(name: str, body: str) -> None:
        (top / name).write_text(body, encoding="utf-8")
        kit.git(top, "add", name)

    clean = "def add(a, b):\n    return a + b\n"
    bad = []
    stage("calc.py", clean)
    bad += ["blocked a clean diff"] * (reply(stop) is not None)
    stage("calc.py", "def add(a, b):\n    # TODO: check types\n    return a + b\n")
    got = reply(stop)
    bad += ["no block on a TODO"] * (got is None)
    bad += ["the block did not name file:line"] * ("calc.py:2" not in str(got))
    bad += ["blocked twice in one session"] * (reply(stop) is not None)
    bad += ["a new session was not blocked"] * (reply(dict(stop, session_id="s2")) is None)
    stage("calc.py", "def add(a, b):\n    pass\n")
    bad += ["a bare pass body was not blocked"] * (reply(dict(stop, session_id="s3")) is None)
    stage("calc.py", clean)
    stage("parse.py", "try:\n    int('1')\nexcept ValueError:\n    pass\n")
    bad += ["blocked a pass in an except clause"] * (reply(dict(stop, session_id="s4")) is not None)
    bad += ["spoke on a PreToolUse event"] * (reply({"hook_event_name": "PreToolUse", "cwd": str(top)}) is not None)
    return kit.report("lift.todo", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
