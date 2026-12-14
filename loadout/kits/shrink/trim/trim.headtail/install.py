"""trim.headtail: cuts a long Bash output to its head, its tail and its error lines, so the cause of a failure survives.

    python -B install.py <repo>

Card 227, bred from trim.shell x trim.checkline. The hook is trim_headtail.py beside this file, built on
loadout/kits/hookkit.py; its selftest is the proof (python -B trim_headtail.py --selftest). Adds one PostToolUse hook
on Bash. Changes what the session reads, never what runs. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "trim_headtail.py", {"PostToolUse": "Bash"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.headtail installed")
