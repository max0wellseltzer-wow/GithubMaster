"""trim.generated: a Read of a lock file, minified file or generated code shows its first 20 lines and its size only.

    python -B install.py <repo>

Card 235, bred from deny.base x trim.rare. The hook is trim_generated.py beside this file, built on
loadout/kits/hookkit.py; its selftest is the proof (python -B trim_generated.py --selftest). Adds one PreToolUse hook on
Read. Changes what the session reads, never what runs. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "trim_generated.py", {"PreToolUse": "Read"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.generated installed")
