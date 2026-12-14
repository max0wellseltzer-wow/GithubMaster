"""guard.rmroot: refuses a rm, mv or find -delete whose path resolves to the filesystem root, home, or outside the checkout.

    PreToolUse hook (Bash):  python -S -B .claude/hooks/guard_rmroot.py --hook
    python guard_rmroot.py --selftest

Why: card 304, bred from wardsmith x bigwrite (crossover). wardsmith lists ways round a guard and bigwrite refuses by
size; this one refuses by where a delete lands. Each path after rm, mv or find -delete has ~ and $VARIABLES expanded,
then is resolved (.. and symlinks followed). It is refused when it is the root, the home folder, or lies outside the
checkout. A relative path is read from the checkout's root.
Cost every session: 0 at start; a few hundred bytes of parse per shell command that starts with rm, mv or find.
Measured: not measured.
"""

from __future__ import annotations

import os
import re
import shlex
import sys
from itertools import takewhile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

SPLIT = re.compile(r"\|\||&&|[;|\n]")


def doomed_paths(command: str) -> list[str]:
    """The path arguments of each rm, mv or find -delete in a command line, as written."""
    out = []
    for part in SPLIT.split(command):
        try:
            words = shlex.split(part)
        except ValueError:
            continue
        if not words:
            continue
        head, args = words[0].rsplit("/", 1)[-1], words[1:]
        if head in ("rm", "mv"):
            out += [w for w in args if not w.startswith("-")]
        elif head == "find" and "-delete" in args:
            out += list(takewhile(lambda w: not w.startswith("-") and w not in ("(", "!"), args))
    return out


def outside(path: str, top: Path) -> str:
    """Where a delete target lands when that is refused, or "" when it stays inside the checkout."""
    home = str(Path.home())                       # Windows expandvars knows %HOME%, not $HOME
    path = path.replace("${HOME}", home).replace("$HOME", home)
    landed = (top / os.path.expandvars(os.path.expanduser(path))).resolve()
    if landed == Path(landed.anchor):
        return "the filesystem root"
    if landed == Path.home().resolve():
        return "the home folder"
    if not landed.is_relative_to(top.resolve()):
        return f"{landed}, outside the checkout"
    return ""


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") != "Bash":
        return None
    top = kit.root(ev)
    for path in doomed_paths(kit.command(ev)):
        why = outside(path, top)
        if why:
            return kit.deny(f"guard.rmroot: {path!r} lands on {why}. Name a path inside the checkout.")
    return None


def selftest() -> int:
    top = kit.sandbox()

    def bash(command: str) -> dict | None:
        return reply({"tool_name": "Bash", "cwd": str(top), "tool_input": {"command": command}})

    bad = []
    bad += ["a delete inside the checkout was refused"] * (bash("rm -rf build/") is not None)
    bad += ["a find -delete inside the checkout was refused"] * (bash("find . -name '*.pyc' -delete") is not None)
    bad += ["a read outside the checkout was refused"] * (bash("ls ../x") is not None)
    for command in ("rm -rf $HOME/x", "rm -rf ../x", "rm -rf /", "mv notes.txt ~/notes.txt"):
        bad += [f"not refused: {command}"] * (bash(command) is None)
    return kit.report("guard.rmroot", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
