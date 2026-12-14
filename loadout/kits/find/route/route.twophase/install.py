"""route.twophase: A card is prepared outside the lead's context, checked claim by claim, and shown only if it passes.

Card 045, far parent `colper`, system 4. Why: a false card costs the lead its trust and its turns; a planted false
claim must never reach it. Core only: the claim marks are three line forms (exists, says, says at a line), not card
052's. Cost every session: 0 at start; one script run a card.
Measured: not measured (it dies if true cards are rejected more than once in ten).

    python <GithubMaster>/loadout/kits/find/route/route.twophase/install.py <repo>      copies twophase.py to .claude/hooks/twophase.py; safe to run again
    python -B twophase.py --selftest      must print OK
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "twophase.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.twophase installed")
