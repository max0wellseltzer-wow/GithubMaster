"""claims.ahead: Flags outcome claims made before any tool result in the turn.

Card 101 (bred from ledger.cite x one-ahead-claims). Stop hook, silent unless an outcome sentence has no tool result
before it in the turn; then one stderr line.
Why: a claim needs its evidence first. Cost every session: one hook run a turn, 0 bytes at start. Measured: not measured.
The hook itself is claims_ahead.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies claims_ahead.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "claims_ahead.py", {'Stop': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.ahead installed")
