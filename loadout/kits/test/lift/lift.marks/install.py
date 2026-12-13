"""A hook refuses a handoff or card line that says `did` or `saw` with no receipt number.

    python <GithubMaster>/loadout/kits/test/lift/lift.marks/install.py <repo>

Card 052. Rests on language assignment 5 (BRAID) and system 4. Why: the reader needs to know how a line is known; a
`did` with no `@N` is a claim with nothing behind it. PreToolUse on Write, Edit and MultiEdit, only for files named
handoff, card, packet or brief. Core only: it checks the form, not that @N is true (lift.cage does that). Cost every
session: one hook run a write, a few characters a line. Floor: a true card passes, 10 of 10. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_marks.py", {'PreToolUse': 'Write|Edit|MultiEdit'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.marks installed")
