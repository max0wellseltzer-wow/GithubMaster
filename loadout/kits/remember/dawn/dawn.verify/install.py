"""dawn.verify: strikes handoff paths and shas that are gone from the checkout (card 274). A SessionStart hook on hookkit.py.

    python -B install.py <repo>          copies dawn_verify.py and hookkit.py to .claude/hooks/, wires SessionStart
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "dawn_verify.py", {"SessionStart": "startup|resume"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("dawn.verify installed")
