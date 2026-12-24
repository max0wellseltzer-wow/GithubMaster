"""trim.zipshare: adds zipshare.py to .claude/hooks/, which prints each tool's outputs by how much they repeat, worst first.

    python -B install.py <repo>

Card 229, bred from suite-compression-redundancy x trim.same. Plain piece: copies zipshare.py beside the workspace's hooks;
nothing is wired into settings and nothing runs until someone calls it. Its selftest is the proof
(python -B zipshare.py --selftest). Changes no settings and runs nothing. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "zipshare.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.zipshare installed")
