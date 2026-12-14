"""reads.samefile: a Read of a file already read this session under another spelling gets one line naming the first spelling.

    python -B install.py <repo>

Card 234, bred from reads.once x trim.paths. Builds the core only: front end over reads.once (it names the alias; it does
not keep reads.once's table). The hook is reads_samefile.py beside this file, built on loadout/kits/hookkit.py; its
selftest is the proof (python -B reads_samefile.py --selftest). Adds one PreToolUse hook on Read. Changes what the
session reads, never what runs. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "reads_samefile.py", {"PreToolUse": "Read"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("reads.samefile installed")
