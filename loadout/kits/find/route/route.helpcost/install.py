"""route.helpcost: A wrapper records a helper's usage as a ledger line, or exits non-zero.

Card 042, resting on F5 (a helper's cost was outside the row). Why: without it no routing piece can be judged.
`python .claude/hooks/helpcost.py run --arm A --task T -- <start line>` appends the helper's usage to
.claude/state/helper-ledger.txt; `helpcost.py verdict RIGHT|WRONG` then moves the run, with its cost, into the ledger of
runs (card 001's ledger_run.py: install ledger.run too, as stack helpers does).
Cost every session: 0 at start, no hook.
Measured: not measured.

    python <GithubMaster>/loadout/kits/find/route/route.helpcost/install.py <repo>      copies helpcost.py to .claude/hooks/helpcost.py; safe to run again
    python -B helpcost.py --selftest      must print OK
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "helpcost.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.helpcost installed")
