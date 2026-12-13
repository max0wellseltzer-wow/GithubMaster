"""spend.reads: Running total of bytes read; one warning at 40% of the window.

    python <GithubMaster>/loadout/kits/limit/spend/spend.reads/install.py <repo>

Adds a PostToolUse hook on Read; copies spend_reads.py and kits/hookkit.py to .claude/hooks/. The total is kept
in the git folder. Why: card 127 (budget.window x budget.lean). Cost every session: 0 at start; one hook run per
Read. Measured: not measured. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "spend_reads.py", {"PostToolUse": "Read"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.reads installed")
