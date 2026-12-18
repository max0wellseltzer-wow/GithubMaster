"""receipts.census: Counts failed tool steps by kind, from a ledger that gets one row per failed call.

    python -B install.py <repo>          copies receipts_census.py and hookkit.py to .claude/hooks/, wires the hook
    python -B receipts_census.py --selftest   the proof; exit 0 means it works

Wires PostToolUse (Bash|Edit|Write). Why: card 110 (bred from `failed-step-census` x `ledger.record`). Cost every session:
0 at start; one append a failed call. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

SCRIPT = "receipts_census.py"


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, SCRIPT, {"PostToolUse": "Bash|Edit|Write"}, "--hook")



if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("receipts.census installed")
