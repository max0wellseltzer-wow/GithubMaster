"""Stop check: a final report whose receipts the session's own command log does not show is sent back.

    python <GithubMaster>/loadout/kits/test/lift/lift.cage/install.py <repo>

Card 058. Rests on language assignment 6; receipt-cage's own record: 1,436 of 1,650 false claims caught, 67% of one kind
missed. Why: a final report can claim what the log does not show. PostToolUse logs each Bash command; Stop checks the
`did @N` / `saw @N` lines of the last reply. Core only: a smaller check than cage.py (no staleness, human yes or path).
Cost every session: one hook run a shell call, one at the end; a failing report costs a turn. Dies if false claims are
no rarer with it. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_cage.py", {'PostToolUse': 'Bash', 'Stop': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.cage installed")
