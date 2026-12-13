"""Install the slow-command check (slow_background.py): a command that took over 100 s before goes to the background.

    python <GithubMaster>/loadout/kits/limit/slow/slow.background/install.py <repo>

Copies slow_background.py and kits/hookkit.py to .claude/hooks/ and adds it on Bash as a PreToolUse,
PostToolUse and PostToolUseFailure hook. Refuses a slow kind once, with how to send it; costs nothing otherwise.
Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "slow_background.py",
                       {"PreToolUse": "Bash", "PostToolUse": "Bash", "PostToolUseFailure": "Bash"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("slow.background installed")
