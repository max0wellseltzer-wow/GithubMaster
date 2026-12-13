"""Install the diff review check (review_diff.py): 20 or more lines written since the last independent review, and
the session is sent back once to have a fresh helper review the diff.

    python <GithubMaster>/loadout/checks/review/review.diff/install.py <repo>

Copies review_diff.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook. One process per stop; when
it blocks, the review costs a helper run: usage spent on purpose to buy quality (quality 40, Q2). Stacks on
anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "review_diff.py", {"Stop": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("review.diff installed")
