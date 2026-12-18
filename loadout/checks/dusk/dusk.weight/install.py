"""dusk.weight: records how many bytes the start loads each session; speaks only when that grows over a week.

The hook itself is dusk_weight.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies dusk_weight.py and hookkit.py to .claude/hooks/, wires SessionEnd and SessionStart
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "dusk_weight.py", {"SessionEnd": "", "SessionStart": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("dusk.weight installed")
