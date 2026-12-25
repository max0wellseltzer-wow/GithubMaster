"""bee.base: copies hive.py, its bots and hookkit.py to <repo>/.claude/hooks/: small-model workers a session calls.

    python -B install.py <repo>      safe to run twice. Nothing is wired: a bee runs when a session or a person calls it.
The script's own selftest is the proof: python -B hive.py --selftest
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "hive.py", "hive-bots.json")
    settings_merge.place(next(p for p in HERE.parents if p.name == "kits"), Path(repo), "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("bee.base installed")
