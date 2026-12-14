"""trim.retry: a command that fails the same way twice gets a 6-line note on the second failure, not the same output again.

    python -B install.py <repo>

Card 236, bred from trim.shellonce x trim.same. The hook is trim_retry.py beside this file, built on
loadout/kits/hookkit.py; its selftest is the proof (python -B trim_retry.py --selftest). Adds one PostToolUse hook on
Bash. Changes what the session reads, never what runs. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "trim_retry.py", {"PostToolUse": "Bash"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.retry installed")
