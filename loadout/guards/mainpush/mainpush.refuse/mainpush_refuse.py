"""Refuses a `git push` that targets main or master: named in the refspec, or bare while that branch is checked out.

    PreToolUse hook (Bash):  python -S -B .claude/hooks/mainpush_refuse.py
    python mainpush_refuse.py --selftest

Seen: `git push origin main`, `HEAD:main`, `x:refs/heads/master`, `+main`, a bare `git push` or `git push origin`
on main, and `git -C <dir> push`. A force push (--force*, -f, -fu, +refspec) or --mirror to another branch
goes to "ask", and so does deleting a remote branch (--delete, -d, :branch). `bash -c '...'` (also sh, zsh, dash) is read through. HEAD as a refspec means the current branch. Commands are split on ; && || | and
newlines; quoting is read with shlex. Not seen: a push hidden in a script file, an alias or a variable.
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
SHELLS = ("bash", "sh", "zsh", "dash")
TAKES = ("-C", "-c", "--git-dir", "--work-tree")      # git options that take a value


def pushes(words: list) -> tuple | None:
    """(directory, refspecs after the remote, forced, deleted) when the words are a git push, else None."""
    if words[:1] != ["git"]:
        return None
    i, where = 1, ""
    while i < len(words) and words[i].startswith("-"):
        where = words[i + 1] if words[i] == "-C" and i + 1 < len(words) else where
        i += 2 if words[i] in TAKES else 1
    if words[i:i + 1] != ["push"]:
        return None
    flags = [w for w in words[i + 1:] if w.startswith("-")]
    args = [w for w in words[i + 1:] if not w.startswith("-")]
    forced = any(f.startswith(("--force", "--mirror")) or (not f.startswith("--") and "f" in f) for f in flags)
    deleted = "--delete" in flags or any(not f.startswith("--") and "d" in f for f in flags) \
        or any(a.lstrip("+").startswith(":") for a in args[1:])          # git push origin :feature deletes it
    every = any(f in ("--all", "--branches", "--mirror") for f in flags)   # every local branch, main among them
    return where, args[1:] + (["(every branch)"] if every else []), forced or any(a.startswith("+") for a in args[1:]), deleted


def target(spec: str) -> str:
    return re.sub(r"^refs/heads/", "", spec.lstrip("+").split(":")[-1])


def ask(text: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": text}}


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    forced_seen, deleted_seen = False, False
    for words in kit.commands(kit.command(ev), slashes=os.name == "nt"):   # through ( ), eval, bash -c, | bash...
        got = pushes(words)
        if got is None:
            continue
        where, specs, forced, deleted = got
        branch = lambda: kit.git(top / where if where else top, "rev-parse", "--abbrev-ref", "HEAD").strip()  # noqa: E731
        local = lambda: kit.git(top / where if where else top, "branch", "--format=%(refname:short)").split()  # noqa: E731
        names = [n for s in specs for n in (local() if s == "(every branch)" else
                                            [branch() if target(s) == "HEAD" else target(s)])] or [branch()]
        if any(n in TRUNKS for n in names):
            return kit.deny("[mainpush.refuse] Pushing to main or master is refused. Push a branch and open a pull request.")
        forced_seen |= forced
        deleted_seen |= deleted
    if deleted_seen:
        return ask("[mainpush.refuse] This push deletes a branch on the remote (--delete, -d or :branch). Its commits "
                   "may exist nowhere else. Confirm this is wanted.")
    if forced_seen:
        return ask("[mainpush.refuse] A force push (or --mirror) rewrites history on the remote. Confirm this is wanted.")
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
                "bash -c 'git -C repo push origin main'", "git push --all origin", "git push origin --all",
                "(git push origin main)", "nice git push origin main", "echo 'git push origin main' | sh"):
        bad += [f"passed: {cmd}"] * (not asks(cmd))
    kit.git(top, "checkout", "-q", "-b", "feat")
    for cmd in ("git push", "git push origin feat", "git push -u origin HEAD", "git pull origin main", "git log main",
                "echo git push origin main", "git push origin feat:other", "ls"):
        bad += [f"refused: {cmd}"] * (asks(cmd))
    for cmd in ("git push --force origin feat", "git push -fu origin feat", "git push --mirror origin",
                "git push origin +feat:feat", "git push --force-with-lease origin feat",
                "git push origin :feat", "git push --delete origin feat", "git push -d origin feat",
                "git push origin +:feat"):
        bad += [f"passed: {cmd}"] * (not asks(cmd))
    bad += ["pushed on feat to main"] * (not asks("git push origin feat:main"))
    return kit.report("MAINPUSH.REFUSE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
