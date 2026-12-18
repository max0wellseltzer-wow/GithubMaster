"""spend.halfway: one line, once a session, when half the budget is gone (card 139).

    python <GithubMaster>/loadout/kits/limit/spend/spend.halfway/install.py <repo>

Copies spend_halfway.py, hookkit.py and budget.bill's bill.py to .claude/hooks/ and adds one PostToolUse hook (matcher
*). The cap is GHM_SPEND_CAP (default 3000000). Cost every session: 0 at start, one hook run a tool call. Measured: not
measured. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parents[1] / "budget" / "budget.bill", repo, "bill.py", "prices.json")
    settings_merge.kit(HERE, repo, "spend_halfway.py", {"PostToolUse": "*"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.halfway installed")
