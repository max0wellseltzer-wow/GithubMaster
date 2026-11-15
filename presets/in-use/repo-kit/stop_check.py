"""Stop hook: before a session may finish, sweep for stray files, then run this repo's checks. Exit 2 on
failure sends Claude back to fix it (exit 1 would let the session end anyway). Installed by
repo-kit/setup_repo.py; the checks live in CHECKS below.

THE SWEEP is the half that actually holds. session_guard.py refuses to CREATE a file outside the layout, but a
script can write one some other way and no interception catches every route. So this looks at the filesystem
afterwards: any new file outside the layout, by whatever means it got there, and the session is simply not
allowed to end. There is nothing to argue with - exit 2 sends it back until the file is filed properly or gone.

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
sys.path.insert(0, str(Path(__file__).resolve().parent))   # the layout lives in one place
try:
    from session_guard import allowed_new, matches
except ImportError:                                        # no guard installed: nothing to sweep against
    allowed_new, matches = None, None
try:
    from rule_guard import is_rule_file                    # rule files are rule_guard.py's: it moves them out
except ImportError:
    def is_rule_file(path: str) -> bool:
        return False


def git(*args: str) -> str:
    res = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return res.stdout.strip() if res.returncode == 0 else ""


def sweep() -> list[str]:
    """New files sitting outside the layout this repo allows. Ignored files never appear."""
    if matches is None:
        return []
    lines = git("status", "--porcelain", "--untracked-files=all").splitlines()
    stray = []
    for line in lines:
        state, _, path = line[:2], line[2:3], line[3:].strip().strip('"')
        if state.strip() not in ("??", "A", "AM"):
            continue
        if not path or path.endswith("/") or is_rule_file(path):
            continue
        if any(matches(path, pattern) for pattern in allowed_new()):
            continue
        stray.append(path)
    return stray


def main() -> int:
    try:
        json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        pass
    stray = sweep()
    if stray:
        listed = "\n".join("  " + path for path in stray[:20])
        print(f"{len(stray)} new file(s) outside the layout this repo allows:\n{listed}\n"
              "Move each one where it belongs, put it in scratch/, or delete it. A new top-level folder is "
              "the owner's call. The session cannot end while they are there.", file=sys.stderr)
        return 2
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
