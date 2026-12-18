"""compact.budget: a PreCompact hook that says how big the summary may be: the bytes the next task is likely to read.

The hook itself is compact_budget.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies compact_budget.py and hookkit.py to .claude/hooks/, wires PreCompact
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "compact_budget.py", {"PreCompact": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("compact.budget installed")
