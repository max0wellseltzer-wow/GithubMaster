"""guard.planted: refuses a bare command name that would run a program committed in the repo (guard_planted.py).

    python <GithubMaster>/loadout/guards/guard/guard.planted/install.py <repo>

PreToolUse on the shell tools (Bash, PowerShell, Monitor). Copies the script and kits/hookkit.py to .claude/hooks/.
Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_planted.py", {"PreToolUse": "Bash|PowerShell|Monitor"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.planted installed")
