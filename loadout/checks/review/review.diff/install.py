"""Install the diff review check (review_diff.py): 80 or more lines written since the last independent review, and
the session is sent back once to have a fresh helper review the diff.

    python <GithubMaster>/loadout/checks/review/review.diff/install.py <repo>
    python install.py --selftest

Copies review_diff.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook. One process per stop; when
it blocks, the review costs a helper run: usage spent on purpose to buy quality (quality 40, Q2). Stacks on
anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "review_diff.py", {"Stop": ""})


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
