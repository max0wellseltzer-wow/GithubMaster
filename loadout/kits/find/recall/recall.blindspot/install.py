"""recall.blindspot: card 203. Installs blindspot.py to .claude/hooks/ (run by hand, with the transcript and memory folders).

    python -B install.py <repo>      copies blindspot.py to .claude/hooks/; safe to run twice
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "blindspot.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.blindspot installed")
