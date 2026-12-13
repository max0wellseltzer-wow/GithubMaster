"""After a Bash command that throws work away (reset --hard, branch -D, stash drop, rm -rf...), the way back is said.

    python <GithubMaster>/loadout/kits/remember/rescue/rescue.reflog/install.py <repo>

Copies rescue_reflog.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook on Bash. The
guards' opposite: never refuses, speaks after, one line. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "rescue_reflog.py", {"PostToolUse": "Bash"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("rescue.reflog installed")
