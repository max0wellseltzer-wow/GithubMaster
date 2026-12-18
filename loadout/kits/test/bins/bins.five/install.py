"""Install the bins.five script (bins_five.py): sorts a pytest log's failures into five bins.

    python <GithubMaster>/loadout/kits/test/bins/bins.five/install.py <repo>

Copies bins_five.py to <repo>/.claude/hooks/. Adds nothing to settings: the script is run on demand. Its selftest is the proof:
`python -S -B bins_five.py --selftest`. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "bins_five.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("bins.five installed")
