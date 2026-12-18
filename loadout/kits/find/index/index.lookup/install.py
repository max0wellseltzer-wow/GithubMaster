"""index.lookup: installs index_lookup.py as a PostToolUse (Grep) hook, with hookkit beside it.

    python -B install.py <repo>      copies the hook and hookkit to <repo>/.claude/hooks/ and wires it
    The script's own selftest is the proof: python -B index_lookup.py --selftest
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "index_lookup.py", {"PostToolUse": "Grep"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.lookup installed")
