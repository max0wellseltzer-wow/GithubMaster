"""Refuses a `git push` that targets main or master: named in the refspec, or bare while that branch is checked out.

    PreToolUse hook (Bash):  python -S -B .claude/hooks/mainpush_refuse.py
    python mainpush_refuse.py --selftest

Seen: `git push origin main`, `HEAD:main`, `x:refs/heads/master`, `+main`, a bare `git push` or `git push origin`
on main, and `git -C <dir> push`. HEAD as a refspec means the current branch. Commands are split on ; && || | and
newlines; quoting is read with shlex. Not seen: a push hidden in a script, an alias or a variable.
"""

from __future__ import annotations

import os
import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

TRUNKS = ("main", "master")
TAKES = ("-C", "-c", "--git-dir", "--work-tree")      # git options that take a value


def pushes(words: list) -> tuple | None:
    """(directory, refspecs after the remote) when the words are a git push, else None."""
    if words[:1] != ["git"]:
        return None
    i, where = 1, ""
    while i < len(words) and words[i].startswith("-"):
        where = words[i + 1] if words[i] == "-C" and i + 1 < len(words) else where
        i += 2 if words[i] in TAKES else 1
    if words[i:i + 1] != ["push"]:
        return None
    args = [w for w in words[i + 1:] if not w.startswith("-")]
    return where, args[1:]


def target(spec: str) -> str:
    return re.sub(r"^refs/heads/", "", spec.lstrip("+").split(":")[-1])


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    for part in re.split(r"&&|\|\||[;|\n]", kit.command(ev)):
        try:
            if os.name == "nt":   # shlex drops a Windows path's backslashes (C:\Users\x would become C:Usersx)
                part = part.replace("\\", "/")
            got = pushes(shlex.split(part))
        except ValueError:
            continue
        if got is None:
            continue
        where, specs = got
        branch = lambda: kit.git(top / where if where else top, "rev-parse", "--abbrev-ref", "HEAD").strip()  # noqa: E731
        names = [branch() if target(s) == "HEAD" else target(s) for s in specs] or [branch()]
        if any(n in TRUNKS for n in names):
            return kit.deny("[mainpush.refuse] Pushing to main or master is refused. Push a branch and open a pull request.")
    return None


def selftest() -> int:
    top = kit.sandbox()
    kit.git(top, "checkout", "-q", "-b", "main")
    bad = []

    def asks(cmd: str) -> bool:
        return reply({"cwd": str(top), "tool_input": {"command": cmd}}) is not None

    for cmd in ("git push origin main", "git push origin HEAD:main", "git push origin x:refs/heads/master", "git push",
                "git push origin", "git push -u origin +main", "git status && git push origin HEAD",
                f'git -C "{top}" push', "git -c a=b push origin master",
                "git --git-dir X push origin main", "git --git-dir=X push origin main", "git --work-tree X push origin main",
                "git --work-tree=X push origin main", "git push --force origin main", "git push -f origin master"):
        bad += [f"passed: {cmd}"] * (not asks(cmd))
    kit.git(top, "checkout", "-q", "-b", "feat")
    for cmd in ("git push", "git push origin feat", "git push -u origin HEAD", "git pull origin main", "git log main",
                "echo git push origin main", "git push origin feat:other", "ls"):
        bad += [f"refused: {cmd}"] * (asks(cmd))
    bad += ["pushed on feat to main"] * (not asks("git push origin feat:main"))
    return kit.report("MAINPUSH.REFUSE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
