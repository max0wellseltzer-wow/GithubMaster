"""worktree.keepsake: before a git worktree is removed, copies the files the removal would destroy, then refuses once (worktree_keepsake.py).

    python <GithubMaster>/loadout/guards/worktree/worktree.keepsake/install.py <repo>

PreToolUse. Copies the script, guard.worktree's guard_worktree.py (its command reading) and kits/hookkit.py to
.claude/hooks/. Stacks on anything, guard.worktree included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parents[1] / "guard" / "guard.worktree", repo, "guard_worktree.py")
    settings_merge.kit(HERE, repo, "worktree_keepsake.py", {"PreToolUse": "Bash|PowerShell|Monitor"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("worktree.keepsake installed")
