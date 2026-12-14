"""nap.gitgc: runs git's auto maintenance at session end, when memory is free (card 271). A SessionEnd hook on hookkit.py.

    python -B install.py <repo>          copies nap_gitgc.py and hookkit.py to .claude/hooks/, wires SessionEnd
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "nap_gitgc.py", {"SessionEnd": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("nap.gitgc installed")
