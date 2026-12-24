"""nap.links: tells the owner of broken links in the notes a turn edited (card 270). A Stop hook on hookkit.py.

    python -B install.py <repo>          copies nap_links.py and hookkit.py to .claude/hooks/, wires Stop
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "nap_links.py", {"Stop": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("nap.links installed")
