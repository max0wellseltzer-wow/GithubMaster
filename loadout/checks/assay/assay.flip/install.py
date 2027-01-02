"""Install the assay.flip script (assay_flip.py): flips one comparison in a source copy and reports KILLED or SURVIVED
(RED ALREADY when the test fails before the flip,
TOO SLOW when it runs past 90 s before the flip).

    python <GithubMaster>/loadout/checks/assay/assay.flip/install.py <repo>

Copies assay_flip.py to <repo>/.claude/hooks/. Adds nothing to settings: the script is run on demand. Its selftest is the proof:
`python -S -B assay_flip.py --selftest`. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "assay_flip.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("assay.flip installed")
