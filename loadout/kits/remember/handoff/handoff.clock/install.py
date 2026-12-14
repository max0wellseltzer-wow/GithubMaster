"""handoff.clock: rewrites relative day words in a handoff to calendar dates, by hand.

The script is handoff_clock.py beside this file; its selftest is the proof.

    python -B install.py <repo>          copies handoff_clock.py to .claude/hooks/; run it there by hand
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "handoff_clock.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("handoff.clock installed")
