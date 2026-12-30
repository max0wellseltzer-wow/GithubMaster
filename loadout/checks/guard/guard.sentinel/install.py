"""guard.sentinel: gives every guard hook ordinary work and names each guard that refuses it (sentinel.py).

    python <GithubMaster>/loadout/checks/guard/guard.sentinel/install.py <repo>

Adds nothing to settings: it copies sentinel.py to .claude/hooks/ so a workspace can run it on demand
(`python -B .claude/hooks/sentinel.py`: the PreToolUse hooks its own settings run). Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "sentinel.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.sentinel installed")
