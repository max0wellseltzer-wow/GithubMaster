"""guard.forcepush: refuses a git push that rewrites or deletes remote history: a force, a +refspec, a delete, a mirror.

    PreToolUse hook (Bash):  python -S -B .claude/hooks/guard_forcepush.py --hook
    python guard_forcepush.py --selftest

Why: card 306, bred from mainpush x wardsmith (heterosis). mainpush refuses one branch; this refuses the force on every
branch, and the +refspec and delete forms. Refused: git push with --force, -f inside a short flag bundle, --delete, -d,
--mirror, a refspec that starts with + or :. --force-with-lease and --force-if-includes are allowed.
Cost every session: 0 at start; one parse per shell command that holds git push.
Measured: not measured.
"""

from __future__ import annotations

import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

SPLIT = re.compile(r"\|\||&&|[;|\n]")
SAFE = ("--force-with-lease", "--force-if-includes")
RISKY = ("--force", "--delete", "--mirror")


def refusal(args: list[str]) -> str:
    """The first push argument that rewrites or deletes remote history, or "" when none does."""
    for word in args:
        if word.startswith("--"):
            name = word.split("=")[0]
            if name in RISKY:
                return word
        elif word.startswith("-") and len(word) > 1 and set("fd") & set(word[1:]):
            return word
        elif word.startswith(("+", ":")):
            return word
    return ""


def rewrites(command: str) -> str:
    """The refused argument of a git push in the command line, or "" when no push there rewrites history."""
    for part in SPLIT.split(command):
        try:
            words = shlex.split(part)
        except ValueError:
            continue
        if words[:1] == ["git"] and "push" in words[1:]:
            why = refusal(words[words.index("push", 1) + 1:])
            if why:
                return why
    return ""


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") != "Bash":
        return None
    why = rewrites(kit.command(ev))
    if not why:
        return None
    return kit.deny(f"guard.forcepush: {why} would rewrite or delete remote history. Push a new commit instead, "
                    "or use --force-with-lease once Max says yes.")


def selftest() -> int:
    refused = ["git push -f origin main", "git push origin +main", "git push origin :old-branch",
               "git push --delete origin old", "git push --mirror origin", "git push -fu origin topic"]
    allowed = ["git push origin feature", "git push -u origin feature",
               "git push --force-with-lease origin feature", "git status"]
    bad = [f"not refused: {line}" for line in refused if not rewrites(line)]
    bad += [f"refused: {line}" for line in allowed if rewrites(line)]
    bad += ["a force after the branch was not refused"] * (not rewrites("git push origin main --force"))
    return kit.report("guard.forcepush", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
