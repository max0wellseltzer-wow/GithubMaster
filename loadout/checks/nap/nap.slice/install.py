"""nap.slice: fits queued background jobs to the idle gap (card 268). A plain script piece: copies nap_slice.py to
.claude/hooks/ where a workspace keeps its tools. Its selftest is nap_slice.py --selftest.

    python -B install.py <repo>
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "nap_slice.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("nap.slice installed")
