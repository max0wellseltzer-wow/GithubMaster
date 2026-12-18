"""index.tombstone: copies index_tombstone.py and hookkit.py to <repo>/.claude/hooks/, where it runs as a plain script.

    python -B install.py <repo>      safe to run twice; the script's own selftest is the proof
    python -B index_tombstone.py --selftest
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KITS = next(p for p in HERE.parents if p.name == "kits")
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "index_tombstone.py")
    settings_merge.place(KITS, Path(repo), "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.tombstone installed")
