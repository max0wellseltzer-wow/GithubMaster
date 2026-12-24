"""trim.ansi: strips colour and cursor escapes from Bash output, keeping the last state of each progress line.

    python -B install.py <repo>

Card 231, bred from trim.quiet x trim.echo. The hook is trim_ansi.py beside this file, built on loadout/kits/hookkit.py;
its selftest is the proof (python -B trim_ansi.py --selftest). Adds one PostToolUse hook on Bash. Changes what the
session reads, never what runs. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "trim_ansi.py", {"PostToolUse": "Bash|PowerShell"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.ansi installed")
