"""recall.diffnote: At session start, prints the memory changelog rows added since the last look. Card 215.

    python -B install.py <repo>      copies recall_diffnote.py and hookkit.py to .claude/hooks/ and wires SessionStart (startup, clear); safe to run twice.
The hook's own selftest is the proof: python -B recall_diffnote.py --selftest
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "recall_diffnote.py", {'SessionStart': 'startup|clear'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.diffnote installed")
