"""Install the answer check (claims_answers.py): a question the owner asked this turn is not left unanswered.

    python <GithubMaster>/loadout/checks/claims/claims.answers/install.py <repo>
    python install.py --selftest

Copies claims_answers.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook. Questions sent while
the session worked count too. One process per stop; no tokens unless it blocks, and then once. Stacks on
anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "claims_answers.py", {"Stop": ""})


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
