"""guard.rmroot: refuses a rm, mv or find -delete that lands on the root, home, or outside the checkout (guard_rmroot.py).

    python <GithubMaster>/loadout/guards/guard/guard.rmroot/install.py <repo>

PreToolUse on Bash. Refuses only a delete or move that lands outside the checkout; silent otherwise. Copies the script
and kits/hookkit.py to .claude/hooks/. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_rmroot.py", {"PreToolUse": "Bash"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.rmroot installed")
