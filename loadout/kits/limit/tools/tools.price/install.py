"""tools.price: adds price.py to .claude/hooks/, which prints the bytes each configured tool entry costs at start.

    python -B install.py <repo>

Card 233, bred from tools.core x context-audit. Plain piece: copies price.py beside the workspace's hooks; nothing is wired
into settings, and nothing runs until someone calls it. Its selftest is the proof (python -B price.py --selftest).
Changes no settings and runs nothing. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "price.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tools.price installed")
