"""Install paidfuse.seat (paidfuse_seat.py): paidfuse.fuse for paid Claude calls that start at the same time. Each takes a seat under a lock before it runs, so of any number started at once exactly those under GHM_PAIDFUSE_LIMIT run.

    python -B install.py <repo>

Why: paidfuse.fuse counts the transcript, which does not hold what sibling subagents are starting at the same moment.
Copies paidfuse_seat.py, ../paidfuse.fuse/paidfuse_fuse.py (which reads the command) and kits/hookkit.py to .claude/hooks/
and adds the first as a PreToolUse on Bash and PowerShell and as a UserPromptSubmit. Use it instead of paidfuse.fuse.
Cost every session: nothing read at start; one hook run per shell call and prompt; one small file in the git folder
once GHM_PAIDFUSE_LIMIT is set. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parent / "paidfuse.fuse", repo, "paidfuse_fuse.py")
    settings_merge.kit(HERE, repo, "paidfuse_seat.py", {"PreToolUse": "Bash|PowerShell", "UserPromptSubmit": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("paidfuse.seat installed")
