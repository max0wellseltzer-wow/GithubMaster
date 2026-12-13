"""recall.halflife: card 205. Installs halflife.py to .claude/hooks/ (run by hand, on the recall ledger folder).

    python -B install.py <repo>      copies halflife.py to .claude/hooks/; safe to run twice
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "halflife.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.halflife installed")
