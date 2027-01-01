"""lift.todo: blocks a Stop while the changed lines still hold a TODO comment, a bare pass body or a stub that raises NotImplementedError.

    Stop hook:  python -S -B .claude/hooks/lift_todo.py --hook
    python lift_todo.py --selftest

Why: card 298, bred from lift.spark x falsifier-view (heterosis). A session calls work finished while a stub is still
in the diff. The hook reads `git diff -U0 HEAD` and the new files git does not track yet (those written since the
session began), looks at added lines only, and blocks once per session with file:line. Not a stub: a `pass` that is not
the body of a def, or is an abstract method's; a NotImplementedError raised in a class (an abstract base) or only named;
a TODO that is not the first word of a comment, or stands on a line that only moved; anything in a text file (.md, .rst, .txt);
anything under .claude/ (the setup, not the work: a fresh GithubMaster setup, not committed yet, sent the first turn back
over the TODO words in this very piece's copy, 2026-12-26).
Cost every session: two git calls at Stop; 0 bytes when the diff is clean. State: one flag in the git folder.
Measured: not measured.
"""

from __future__ import annotations

import ast
import json
import re
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

# breedGHM: TODO is this piece's subject (it finds them), so the word is no gap here
STUB = re.compile(r"(?:#|//|/\*|\*|<!--|--)\s*@?TODO\b|\braise\s+NotImplementedError\b")
OPENER = re.compile(r"^\s*(async\s+)?def\s.*:\s*$")
TEXT = (".md", ".rst", ".txt")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)")
STATE = "lift-todo.json"


def stubs_in(top: Path, diff: str) -> list[str]:
    """file:line for each added line that is a stub, numbered in the new file."""
    found, path, number = [], "", 0
    gone = {raw[1:].strip() for raw in diff.splitlines() if raw.startswith("-")}
    for raw in diff.splitlines():
        if raw.startswith("+++ "):
            path = raw[6:] if raw.startswith("+++ b/") else ""
        elif HUNK.match(raw):
            number = int(HUNK.match(raw).group(1))
        elif raw.startswith("+") and path:
            line = raw[1:]
            stub = STUB.search(line) and line.strip() not in gone and not in_class(top / path, number, line)
            if not path.endswith(TEXT) and not path.startswith(".claude/") and (stub or line.strip() == "pass" and opens_body(top / path, number)):
                found.append(f"{path}:{number}")
            number += 1
    return found


def in_class(source: Path, number: int, line: str) -> bool:
    """True when a NotImplementedError on that line stands inside a class: the way Python writes an abstract base."""
    if "NotImplementedError" not in line or source.suffix != ".py":
        return False
    try:
        tree = ast.parse(source.read_text(encoding="utf-8", errors="replace"))
    except (OSError, SyntaxError, ValueError):
        return False
    return any(isinstance(n, ast.ClassDef) and n.lineno <= number <= (n.end_lineno or 0) for n in ast.walk(tree))


def fresh(top: Path, transcript: str) -> str:
    """The files git does not track yet as one more diff, all lines added: those written since the session's first row."""
    since = 0.0
    try:
        with open(transcript, encoding="utf-8", errors="replace") as rows:
            stamp = next((s for s in (json.loads(r).get("timestamp") for r in rows if '"timestamp"' in r) if s), "")
            since = datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except (OSError, ValueError, AttributeError):
        pass
    out = []
    for name in filter(None, kit.git(top, "ls-files", "-z", "--others", "--exclude-standard").split("\0")):
        try:
            if (top / name).stat().st_mtime >= since and (top / name).stat().st_size < 1_000_000:
                body = (top / name).read_text(encoding="utf-8").split("\n")
                out += [f"+++ b/{name}", "@@ -0,0 +1 @@", *("+" + line.rstrip("\r") for line in body)]
        except (OSError, ValueError):
            continue
    return "\n".join(out)


def opens_body(source: Path, number: int) -> bool:
    """True when the line above line `number` in the file is a def header, and the def is not marked abstract."""
    try:
        lines = source.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return False
    return number >= 2 and bool(OPENER.match(lines[number - 2])) and not (number >= 3 and "abstractmethod" in lines[number - 3])


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop":
        return None
    top = kit.root(ev)
    session = str(ev.get("session_id") or "none")
    if kit.load(top, STATE).get("blocked") == session:
        return None
    found = stubs_in(top, kit.git(top, "diff", "-U0", "HEAD") + "\n" + fresh(top, str(ev.get("transcript_path") or "")))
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
    # 2026-12-24: a stub in a new file was missed; an abstract class, an empty error class and a note's TODO were blocked
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-qm", "t")
    (top / "new").mkdir()
    fine = {"new/base.py": "class Shape:\n    def area(self):\n        raise NotImplementedError\n\nclass MyError(Exception):\n    pass\n",
            "new/note.md": "TODO: ask Ana\n", "new/finder.py": "WORD = 'TODO'\ntry:\n    x = 1\nexcept NotImplementedError:\n    x = 2\n",
            "new/abc_.py": "import abc\n\n@abc.abstractmethod\ndef f():\n    pass\n"}
    for name, body in fine.items():
        (top / name).write_text(body, encoding="utf-8")
    got = reply(dict(stop, session_id="s5"))
    bad += [f"blocked ordinary Python or a note: {got}"] * (got is not None)
    (top / ".claude" / "hooks").mkdir(parents=True, exist_ok=True)
    (top / ".claude" / "hooks" / "setup.py").write_text("def one():\n    pass\n", encoding="utf-8")
    bad += ["blocked the setup's own files"] * (reply(dict(stop, session_id="s5b")) is not None)
    (top / "new" / "stub.py").write_text("def one():\n    pass\n\ndef two():\n    raise NotImplementedError\n", encoding="utf-8")
    got = str(reply(dict(stop, session_id="s6")))
    bad += [f"stubs in a new file were missed: {got}"] * ("new/stub.py:2, new/stub.py:5." not in got)
    (top / "new" / "stub.py").unlink()
    (top / "old.py").write_text("# TODO: later\n" + clean, encoding="utf-8")
    note = top / ".git" / "t.jsonl"
    note.write_text('{"type": "mode"}\n{"type": "user", "timestamp": "2099-01-01T00:00:00.000Z"}\n', encoding="utf-8")
    bad += ["a new file from before the session was blocked"] * (reply(dict(stop, session_id="s7", transcript_path=str(note))) is not None)
    kit.git(top, "add", "old.py")
    kit.git(top, "commit", "-qm", "t")
    (top / "old.py").write_text(clean + "# TODO: later\n", encoding="utf-8")
    bad += ["a TODO that only moved was blocked"] * (reply(dict(stop, session_id="s8")) is not None)
    return kit.report("lift.todo", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
