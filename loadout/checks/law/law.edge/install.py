"""law.edge: the constitution speaks when a session edits the code that holds one of its articles.

    python -B install.py <repo>          copies law_edge.py and hookkit.py to .claude/hooks/, wires PostToolUse
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "law_edge.py", {"PostToolUse": "Edit|Write|MultiEdit|Bash"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("law.edge installed")
