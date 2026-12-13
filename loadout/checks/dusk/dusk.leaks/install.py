"""dusk.leaks: lists the background processes a session left running when it ends. Lists only.

The hook itself is dusk_leaks.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies dusk_leaks.py and hookkit.py to .claude/hooks/, wires SessionEnd
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "dusk_leaks.py", {"SessionEnd": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("dusk.leaks installed")
