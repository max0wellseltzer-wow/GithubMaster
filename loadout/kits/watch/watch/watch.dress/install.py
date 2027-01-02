"""watch.dress: text that cannot be read on its background is named at the edit that writes it.

Why: watch.design says whether a colour is in the system, never whether the text on it can be read. A palette
used wrongly (the canvas colour as text on the canvas) passes it.
What it adds: watch_dress.py, index_design.py (index.design's reader, shared) and hookkit.py in .claude/hooks/; a
PostToolUse hook on Edit, Write and MultiEdit. Also `--check` on a DESIGN.md before a page is built from it.
Cost every session: 0 bytes at start; silent unless a rule the edit touched is under WCAG contrast.

    python -B install.py <repo>          copies the scripts and hookkit.py to .claude/hooks/, wires the hook
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(settings_merge.find_piece("index.design"), repo, "index_design.py")
    settings_merge.kit(HERE, repo, "watch_dress.py", {"PostToolUse": "Edit|Write|MultiEdit"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("watch.dress installed")
