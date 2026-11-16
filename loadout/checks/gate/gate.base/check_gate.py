"""The gate: every command in config/checks.txt must pass. Installed by gate.base as
.claude/hooks/check_gate.py. Standard library only.

    Stop hook     runs the list when there is work to check (uncommitted changes, or commits not yet
                  pushed). The first failure refuses to let the session end (exit 2) and prints the
                  last lines of its output. Claude Code caps a Stop hook's refusals, so a check that
                  cannot pass does not loop forever; the session must then say so in its last message.
    --run         runs the whole list now, whatever the state, and reports each line. Exit 1 on a
                  failure. This is what a git pre-commit hook calls, so a commit made by any route
                  meets the same list.
    --list        prints the commands.

A guard refuses an action; a check gives a verdict. Each check is one command that exits 0 or does not.
The list is one command per line, run from the repo root, `#` for comments. Only an installer adds a
line (settings_merge.check); the file is in config/do-not-edit.txt and denied to the editing tools,
because a session that can delete a failing check will.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
CHECKS = "config/checks.txt"
TAIL = 30


def commands() -> list[str]:
    path = ROOT / CHECKS
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []
    return [line.strip() for line in lines if line.strip() and not line.strip().startswith("#")]


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.stdout.strip() if done.returncode == 0 else ""


def run(command: str) -> tuple[bool, str]:
    done = subprocess.run(command, cwd=ROOT, shell=True, capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    return done.returncode == 0, "\n".join((done.stdout + done.stderr).strip().splitlines()[-TAIL:])


def run_all() -> int:
    failed = 0
    for command in commands():
        ok, tail = run(command)
        print(("ok      " if ok else "FAILED  ") + command)
        if not ok:
            failed += 1
            print("\n".join("    " + line for line in tail.splitlines()))
    print(f"GATE {'FAILED' if failed else 'OK'} ({len(commands())} checks)")
    return 1 if failed else 0


def stop() -> int:
    if not (git("status", "--porcelain") or git("rev-list", "@{u}..HEAD")):
        return 0
    for command in commands():
        ok, tail = run(command)
        if not ok:
            print(f"CHECK FAILED: `{command}`. Fix what it names before finishing. If it needs a decision "
                  f"that is Max's, ask him and say so in your final message; do not work around it.\n{tail}",
                  file=sys.stderr)
            return 2
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--list" in sys.argv:
        print("\n".join(commands()) or "(no checks)")
        return 0
    if "--run" in sys.argv:
        return run_all()
    try:
        json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        pass
    return stop()


if __name__ == "__main__":
    sys.exit(main())
