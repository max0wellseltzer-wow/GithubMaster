"""spend.receipt: one line per session, appended to scratch/spend/receipts.csv at Stop (card 140).

    python <GithubMaster>/loadout/kits/limit/spend/spend.receipt/install.py <repo>

Copies spend_receipt.py, hookkit.py and budget.bill's bill.py to .claude/hooks/, adds one Stop hook, and allows the new
file scratch/spend/receipts.csv. Cost every session: 0 at start, one hook run a turn. Measured: not measured. Safe to
run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parents[1] / "budget" / "budget.bill", repo, "bill.py")
    settings_merge.kit(HERE, repo, "spend_receipt.py", {"Stop": ""}, "--hook")
    settings_merge.allow_new(repo, ["scratch/spend/receipts.csv"], "spend.receipt")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.receipt installed")
