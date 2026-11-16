"""Stop hook: before a session may finish, run this repo's checks. Exit 2 on failure sends Claude back to fix it
(exit 1 would let the session end anyway). Installed by repo-kit/setup_repo.py; the checks live in CHECKS below.

Runs only when there is work to check: uncommitted changes, or commits not yet pushed. Claude Code caps a Stop hook
at 8 consecutive continuations, so a check that cannot pass does not loop forever; the session must then say so.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

CHECKS: list[str] = []  # filled in by setup_repo.py
ROOT = Path(__file__).resolve().parents[2]


def git(*args: str) -> str:
    res = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return res.stdout.strip() if res.returncode == 0 else ""


def main() -> int:
    try:
        json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        pass
    if not CHECKS or not (git("status", "--porcelain") or git("rev-list", "@{u}..HEAD")):
        return 0
    for cmd in CHECKS:
        res = subprocess.run(cmd, cwd=ROOT, shell=True, capture_output=True, text=True)
        if res.returncode != 0:
            tail = "\n".join((res.stdout + res.stderr).strip().splitlines()[-30:])
            print(f"CHECK FAILED: `{cmd}` (exit {res.returncode}). Fix it before finishing, or say plainly in your "
                  f"final message that it still fails and why.\n{tail}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
