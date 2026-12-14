"""nap.blur: partial correlation of hour with turn errors, tool count held fixed (card 272). A plain script piece:
copies nap_blur.py to .claude/hooks/. Its selftest is nap_blur.py --selftest.

    python -B install.py <repo>
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "nap_blur.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("nap.blur installed")
