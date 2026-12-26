"""Install the lockout check (claims_blocked.py): "I'm locked out" is not said when nothing was refused, nor in place of
which call was refused and why.

    python <GithubMaster>/loadout/checks/claims/claims.blocked/install.py <repo>

Sibling of claims.deeds (what a reply says was done); this one checks the excuse for what was not. Copies
claims_blocked.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook. No model.
Cost every session: no bytes at start, one process a stop, tokens only when it sends back, and then once.
Measured: acted scenes only, the one of 2026-12-16 among them. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "claims_blocked.py", {"Stop": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.blocked installed")
