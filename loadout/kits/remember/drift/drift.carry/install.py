"""drift.carry: carries the open drifted claims from the session ledger into HANDOFF.md, shown at the next start (card 246).

    python -B <GithubMaster>/loadout/kits/remember/drift/drift.carry/install.py <repo>

Copies drift_carry.py and hookkit.py to .claude/hooks/ and adds a Stop hook and a SessionStart hook for startup. The
script's own --selftest is the proof. It writes only into HANDOFF.md when that file exists. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "drift_carry.py", {"Stop": "", "SessionStart": "startup"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("drift.carry installed")
