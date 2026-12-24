"""streak.return: one line when a session comes back to a file it keeps adding to; it advises, never blocks.

    python -B install.py <repo>          copies streak_return.py and hookkit.py to .claude/hooks/, wires PostToolUse
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "streak_return.py", {"PostToolUse": "Edit|Write|MultiEdit"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("streak.return installed")
