"""law.edge: the constitution speaks when a session edits the code that holds one of its articles.

    python -B install.py <repo>          copies law_edge.py and hookkit.py to .claude/hooks/, wires PostToolUse
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "law_edge.py", {"PostToolUse": "Edit|Write|MultiEdit|Bash"}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
