"""dusk.rotate: keeps the scratch folders small at session end (card 276). A SessionEnd hook on hookkit.py.

    python -B install.py <repo>          copies dusk_rotate.py and hookkit.py to .claude/hooks/, wires SessionEnd
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "dusk_rotate.py", {"SessionEnd": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("dusk.rotate installed")
