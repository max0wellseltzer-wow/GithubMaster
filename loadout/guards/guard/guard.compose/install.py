"""guard.compose: before `docker compose up`, the ports open to every network and the passwords printed in the file are put to the person (guard_compose.py).

    python <GithubMaster>/loadout/guards/guard/guard.compose/install.py <repo>

PreToolUse. Copies the script and kits/hookkit.py to .claude/hooks/. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_compose.py", {"PreToolUse": "Bash|PowerShell"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.compose installed")
