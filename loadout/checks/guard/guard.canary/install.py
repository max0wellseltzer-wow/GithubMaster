"""guard.canary: proves the guards a workspace has still refuse the bad input they exist for (canary.py).

    python <GithubMaster>/loadout/checks/guard/guard.canary/install.py <repo>

Adds nothing to settings: it copies canary.py to .claude/hooks/ so a workspace can run it on demand
(`python -B .claude/hooks/canary.py`). Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "canary.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.canary installed")
