"""nap.gap: measures the idle gap between a finished turn and the next prompt (card 267).

    python -B install.py <repo>          copies nap_gap.py and hookkit.py to .claude/hooks/, wires Stop and UserPromptSubmit
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "nap_gap.py", {'Stop': '', 'UserPromptSubmit': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("nap.gap installed")
