"""recall.contradict: copies contradict.py to <repo>/.claude/hooks/ so it can be run from there. Card 210.

    python -B install.py <repo>      adds the script; safe to run twice. Nothing is wired: it runs when someone runs it.
The script's own selftest is the proof: python -B contradict.py --selftest
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "contradict.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.contradict installed")
