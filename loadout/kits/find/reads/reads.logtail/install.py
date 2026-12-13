"""reads.logtail: a Read of a big log file starts at its tail and lists the lines that match the task's words.

    python -B install.py <repo>

Card 228, bred from reads.fence x reads.search. The hook is reads_logtail.py beside this file, built on
loadout/kits/hookkit.py; its selftest is the proof (python -B reads_logtail.py --selftest). Adds one PreToolUse hook on
Read. Changes what the session reads, never what runs. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "reads_logtail.py", {"PreToolUse": "Read"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("reads.logtail installed")
