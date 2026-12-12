"""Install the pycache sweep (sweep_pycache.py): after a command runs Python, the __pycache__ it left is removed.

    python <GithubMaster>/loadout/checks/sweep/sweep.pycache/install.py <repo>

Copies sweep_pycache.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook on Bash. Only
folders holding nothing but .pyc files go; virtual environments and .git are never walked. Says nothing. Stacks
on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "sweep_pycache.py", {"PostToolUse": "Bash"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sweep.pycache installed")
