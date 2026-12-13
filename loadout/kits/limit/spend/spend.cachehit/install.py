"""spend.cachehit: prints what share of input came from cache, once a turn (card 133).

    python <GithubMaster>/loadout/kits/limit/spend/spend.cachehit/install.py <repo>

Copies spend_cachehit.py, hookkit.py and budget.bill's bill.py (the transcript reader) to .claude/hooks/ and adds one
Stop hook. Cost every session: 0 at start, one hook run a turn. Measured: not measured. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parents[1] / "budget" / "budget.bill", repo, "bill.py")
    settings_merge.kit(HERE, repo, "spend_cachehit.py", {"Stop": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("spend.cachehit installed")
