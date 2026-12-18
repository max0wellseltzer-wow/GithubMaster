"""handoff.size: sums the bytes of the files a handoff names, and lists the largest to drop until under a cap (card 242).

    python -B <GithubMaster>/loadout/kits/remember/handoff/handoff.size/install.py <repo>

Copies handoff_size.py to .claude/hooks/ and changes no setting: a person runs it on a handoff. Its own --selftest is
the proof. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "handoff_size.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("handoff.size installed")
