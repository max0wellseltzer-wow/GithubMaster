"""The gate: every command in config/checks.txt must pass. Installed by gate.base as
.claude/hooks/check_gate.py. Standard library only.

    Stop hook     runs the list when there is work to check (uncommitted changes, or commits not yet
                  pushed). A failure sends the session back once, with the last lines of the check's
                  output (exit 2). If the check still fails when the session stops again, the response
                  is shut down there and Max is shown why (`continue: false`). One attempt, not Claude
                  Code's eight: seven more rounds of the same failure fix nothing and cost a turn each.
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


def stop(event: dict) -> int:
    if not (git("status", "--porcelain") or git("rev-list", "@{u}..HEAD")):
        return 0
    for command in commands():
        ok, tail = run(command)
        if ok:
            continue
        if event.get("stop_hook_active"):        # already sent back this turn, and a check fails: end it here
            print(json.dumps({"continue": False, "stopReason":
                  f"GATE FAILED: `{command}` fails after the session was sent back to fix it. "
                  f"This work is not finished.\n{tail}"}))
            return 0
        print(f"CHECK FAILED: `{command}`. You get one attempt: fix what it names, then finish. If a check "
              f"still fails when you stop again, the response is shut down there and Max is shown the failure. "
              f"If only Max can fix it, say so now; do not work around it.\n{tail}", file=sys.stderr)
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
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}
    return stop(event)


if __name__ == "__main__":
    sys.exit(main())
