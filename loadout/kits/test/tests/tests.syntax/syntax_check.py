"""A file an edit left unparsable is said at once, in the same turn, not found by the next command that trips on it.

    PostToolUse hook for Edit, Write and MultiEdit:  python -S -B .claude/hooks/syntax_check.py
    python syntax_check.py --selftest

The usual loop after an edit is three turns: edit, run something, read that it would not even parse, edit again.
The middle turn exists only to learn what a parser knows in milliseconds, and every turn re-reads the whole context.
This hook parses the file just edited and, only when it no longer parses, gives the session the error with its line
and column as context of the edit's own turn. Python is compiled in this process (`compile`), JSON and TOML are
loaded (the standard library's json and tomllib), JavaScript is checked with `node --check` and shell with `bash -n`
when those programs are on PATH (each capped at SECONDS). Any other file, a file over CAP bytes, a missing program:
nothing is said. Silent when the file parses: no tokens. Any text file holding a merge-conflict marker (the three-line
shape, or one marker line with its one label as git writes it) is said too, a turn before conflict.markers would send it back at the stop (merged from
Forge's syntax piece, 2026-12-10).
A file a shell command wrote by name (`cat >> app.js`, `sed -i`) is parsed too, where hookkit lies beside this file: a trial
session of 2026-12-29 wrote a broken app.js that way and heard nothing.
nearest: tests.autotest (after a .py edit, the repo's tests, which costs a test run); delta: here only whether the
file parses, for more kinds of file, in milliseconds, and nothing at all when it does. Standard library only; no state.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

CAP = 2_000_000
MARKER = re.compile(r"^(?:<{7}(?: [^\n]*)?\n(?:[^\n]*\n)*?={7}\n(?:[^\n]*\n)*?>{7}(?: |$)|[<>]{7} \S+[ \t]*$)", re.M)
# a marker is the three-line shape, or one line as git writes it ("<<<<<<< HEAD": seven < or > and one label);
# prose that starts with seven < and goes on in words, or a lone ======= heading underline, is not
SECONDS = 10
SOURCE = {".py", ".pyw", ".json", ".toml", ".js", ".mjs", ".cjs", ".sh", ".bash"}


def program_for(name: str) -> str:
    """The program PATH names, but never System32's WSL bash: with no Linux installed it fails every file, so each
    .sh would be told as broken. Git for Windows' bash (next to git.exe) is used instead, or nothing."""
    found = shutil.which(name) or ""
    if name != "bash" or "system32" not in found.lower():
        return found
    git = shutil.which("git")
    for near in ((Path(git).resolve().parent.parent / sub / "bash.exe") for sub in ("bin", "usr/bin")) if git else ():
        if near.is_file():
            return str(near)
    return ""


def problem(path: Path) -> str:
    """The parse error of one file, or "" when it parses or cannot be checked here."""
    if not path.is_file() or path.stat().st_size > CAP:
        return ""
    kind = path.suffix.lower()
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return ""
    marker = MARKER.search(text)
    if marker:                                           # any text file: a conflict left in breaks it whatever it is
        return f"line {text.count(chr(10), 0, marker.start()) + 1}: a merge-conflict marker is left in the file"
    try:
        if kind in (".py", ".pyw"):
            compile(text, str(path), "exec", dont_inherit=True)
        elif kind == ".json":
            json.loads(text)
        elif kind == ".toml":
            import tomllib
            tomllib.loads(text)
        elif kind in (".js", ".mjs", ".cjs", ".sh", ".bash"):
            program = ["node", "--check"] if kind.endswith("js") else ["bash", "-n"]
            program[0] = program_for(program[0])      # as PATH says: Windows itself runs System32's WSL bash first
            if not program[0]:
                return ""
            done = subprocess.run([*program, str(path)], capture_output=True, text=True, timeout=SECONDS,
                                  encoding="utf-8", errors="replace")
            return "" if done.returncode == 0 else " ".join((done.stderr or done.stdout).split())[:400]
    except SyntaxError as error:
        return f"line {error.lineno}, column {error.offset}: {error.msg}"
    except ValueError as error:                              # json.JSONDecodeError and tomllib.TOMLDecodeError
        return str(error)[:400]
    except (ImportError, OSError, subprocess.TimeoutExpired):
        return ""
    return ""


def shell_broke(told: dict) -> dict | None:
    """The first file a shell command just wrote (`cat >> app.js`, `sed -i`) inside the workspace that does not parse."""
    try:
        import hookkit
    except ImportError:                                      # installed alone, without the kit: edits only
        return None
    top = Path(str(told.get("cwd") or ".")).resolve()
    for name in hookkit.writes(str(told.get("tool_name")), told.get("tool_input") if isinstance(told.get("tool_input"), dict) else {})[:5]:
        path = (top / name).resolve()
        found = problem(path) if path.is_relative_to(top) and path.suffix.lower() in SOURCE else ""
        if found:
            return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": f"[tests.syntax: {name} no longer parses: {found}]"}}
    return None


def reply(told: dict) -> dict | None:
    if told.get("hook_event_name") == "PostToolUse" and told.get("tool_name") in ("Bash", "PowerShell"):
        return shell_broke(told)
    if told.get("hook_event_name") != "PostToolUse" or told.get("tool_name") not in ("Edit", "Write", "MultiEdit"):
        return None
    name = str((told.get("tool_input") or {}).get("file_path") or "")
    found = problem(Path(name)) if name else ""
    if not found:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                   "additionalContext": f"[tests.syntax: {name} no longer parses: {found}]"}}


def selftest() -> int:
    import tempfile
    bad, root = [], Path(tempfile.mkdtemp())
    def edit(name, text):
        (root / name).write_text(text, encoding="utf-8")
        return reply({"hook_event_name": "PostToolUse", "tool_name": "Edit", "tool_input": {"file_path": str(root / name)}})
    broken = edit("a.py", "def f(:\n    return 1\n")
    bad += ["a broken .py was not said"] * (not broken or "line 1" not in broken["hookSpecificOutput"]["additionalContext"])
    bad += ["a good .py was said"] * (edit("b.py", "def f():\n    return 1\n") is not None)
    bad += ["a broken .json was not said"] * (edit("c.json", '{"a": 1,}') is None)
    bad += ["a good .json was said"] * (edit("d.json", '{"a": 1}') is not None)
    bad += ["a broken .toml was not said"] * (edit("e.toml", "a = = 1\n") is None)
    bad += ["a file of another kind was said"] * (edit("f.md", "# {{{ not code") is not None)
    marked = edit("n.md", "x\n<<<<<<< HEAD\ny\n=======\nz\n>>>>>>> b\n")
    bad += ["a conflict marker was not said with its line"] * (not marked or "line 2" not in marked["hookSpecificOutput"]["additionalContext"])
    bad += ["a heading underline was taken for a marker"] * (edit("r.md", "a\n=======\nheading\n") is not None)
    real, git_home = shutil.which, root / "Git"
    (git_home / "cmd").mkdir(parents=True)
    (git_home / "bin").mkdir()
    (git_home / "bin" / "bash.exe").write_text("", encoding="utf-8")
    try:                                     # Windows as Max's PC has it: PATH finds System32's WSL bash first
        shutil.which = lambda n: r"C:\Windows\System32\bash.exe" if n == "bash" else None
        bad += ["System32's WSL bash was used"] * (program_for("bash") != "")
        shutil.which = lambda n: (r"C:\Windows\System32\bash.exe" if n == "bash"
                                  else str(git_home / "cmd" / "git.exe") if n == "git" else None)
        bad += ["Git for Windows' bash was not found next to git"] * (program_for("bash") != str((git_home / "bin" / "bash.exe").resolve()))
    finally:
        shutil.which = real
    if program_for("bash"):
        bad += ["a broken .sh was not said"] * (edit("g.sh", "if then fi\n") is None)
        bad += ["a good .sh was said"] * (edit("h.sh", "echo ok\n") is not None)
    bad += ["another tool was answered"] * (reply({"hook_event_name": "PostToolUse", "tool_name": "Read",
                                                    "tool_input": {"file_path": str(root / "a.py")}}) is not None)
    sys.path[:0] = [str(p / "kits") for p in Path(__file__).resolve().parents if p.name == "loadout"][:1]
    shell = lambda line: reply({"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": str(root), "tool_input": {"command": line}})  # noqa: E731
    (root / "k.json").write_text('{"a": 1,}', encoding="utf-8")
    bad += ["a .json a shell command broke was not said"] * (shell("cat >> k.json <<'E'\nx\nE") is None)
    bad += ["a command that only reads was answered"] * (shell("cat k.json") is not None)
    bad += ["a .json a shell command wrote well was said"] * (shell("echo 1 > d.json") is not None)
    for item in bad:
        print("  " + item)
    print("TESTS SYNTAX FAILED" if bad else "TESTS SYNTAX OK")
    return 1 if bad else 0


def _dict(event):
    return event if isinstance(event, dict) else {}


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        answer = reply(_dict(json.loads(sys.stdin.read() or "{}")))
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                        # nothing said is better than a wrong error
        pass
    sys.exit(0)
