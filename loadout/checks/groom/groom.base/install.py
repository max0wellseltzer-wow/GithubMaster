"""Install the groom script (groom.py): finds names nothing binds, dead links, skill headers that will not load and
hooks naming a missing file, in any repo, without running its code.

    python <GithubMaster>/loadout/checks/groom/groom.base/install.py <repo>

Copies groom.py to <repo>/.claude/hooks/. Adds nothing to settings: the script is run on demand. Its selftest is the proof:
`python -S -B groom.py --selftest`. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "groom.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("groom installed")
