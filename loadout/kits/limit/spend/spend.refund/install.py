"""spend.refund: carries up to 20% of last session's unused budget into this one (card 138).

    python <GithubMaster>/loadout/kits/limit/spend/spend.refund/install.py <repo>

Copies spend_refund.py, hookkit.py and budget.bill's bill.py to .claude/hooks/ and adds one SessionStart hook
(startup). Base cap: GHM_SPEND_CAP (default 3000000). Cost every session: about 60 bytes at start when something
carries. Measured: not measured. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parents[1] / "budget" / "budget.bill", repo, "bill.py")
    settings_merge.kit(HERE, repo, "spend_refund.py", {"SessionStart": "startup"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.refund installed")
