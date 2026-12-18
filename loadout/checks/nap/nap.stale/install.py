"""Install the nap.stale script (nap_stale.py): lists card files with no commit in N days.

    python <GithubMaster>/loadout/checks/nap/nap.stale/install.py <repo>

Copies nap_stale.py to <repo>/.claude/hooks/. Adds nothing to settings: the script is run on demand. Its selftest is the proof:
`python -S -B nap_stale.py --selftest`. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "nap_stale.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("nap.stale installed")
