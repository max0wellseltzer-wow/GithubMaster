"""spend.subagent: Adds subagent result bytes to a total and prints a stop note at a limit.

    python <GithubMaster>/loadout/kits/limit/spend/spend.subagent/install.py <repo>

Adds a PostToolUse hook on Task and Read (Read: spend.reads' byte total, folded 2026-12-18); copies spend_subagent.py and kits/hookkit.py to .claude/hooks/. The running
total is scratch/spend/sub.json. Why: card 126 (budget.count x budget.stop). Cost every session: 0 at start; one
hook run per Task call. Measured: not measured. Stacks on anything. Safe to run again.

    python <GithubMaster>/loadout/kits/limit/spend/spend.subagent/spend_subagent.py --selftest   (the script's own selftest; this install.py takes only <repo>)
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "spend_subagent.py", {"PostToolUse": "Task|Read"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.subagent installed")
