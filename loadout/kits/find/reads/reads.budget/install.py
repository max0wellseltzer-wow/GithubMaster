"""reads.budget: wires reads_budget.py as a PreToolUse hook on Read, with hookkit and trim.shell's read_outline.py beside it.
Card 222 of breed batch 03; bred from reads.outline x reads.once, both retired 2026-12-24 (early reads whole, outlines only after a budget).

    python <GithubMaster>/loadout/kits/find/reads/reads.budget/install.py <repo>

The first 40 reads of a task pass whole; after that reads pass while they stay under the budget (300000 bytes in the
script), then come back as outlines. Needs nothing else installed: read_outline.py is copied beside the hook.
Cost every session: one hook run per Read; a small state file in the git folder. Measured: not measured.
Safe to run again. The script's --selftest is the proof.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, Path(repo), "reads_budget.py", {"PreToolUse": "Read"}, "--hook")
    settings_merge.place(settings_merge.find_piece("trim.shell"), Path(repo), "read_outline.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("reads.budget installed")
