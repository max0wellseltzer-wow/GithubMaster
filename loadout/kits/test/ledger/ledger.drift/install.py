"""ledger.drift: Counts ledger rows whose file hash has changed.

Card 109, bred from `ledger.asof` x `drift-anchor-math-session` (symbiogenesis). Why: a ledger row that rests on
a file stays believed after the file changes; at startup the session is told how many rows are stale.
Cost every session: 0 at start when nothing is stale, about 200 bytes when rows are; one hook run a session, one at each Stop
and one a prompt (it answers only a wish to be told when a file changes, with the command that writes the row).
Measured: not measured.
The hook itself is ledger_drift.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof (python -B ledger_drift.py --selftest).

    python -B install.py <repo>          copies ledger_drift.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "ledger_drift.py", {'SessionStart': 'startup', 'Stop': '', 'UserPromptSubmit': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("ledger.drift installed")
