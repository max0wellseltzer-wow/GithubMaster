"""spend.split: Splits the budget into a main cap and a probe cap; counts Task spend against the probe cap.

    python <GithubMaster>/loadout/kits/limit/spend/spend.split/install.py <repo>

Adds a SessionStart (startup) hook and a PreToolUse hook on Task; copies spend_split.py and kits/hookkit.py to
.claude/hooks/. Max sets scratch/spend/split.json; default 500000 tokens, 80/20, main never below 80%.
Why: card 124 (prompt-portfolio-budget x budget.cap). Cost every session: about 120 bytes at start; one hook run
per Task call. Measured: not measured. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "spend_split.py", {"SessionStart": "startup", "PreToolUse": "Task"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.split installed")
