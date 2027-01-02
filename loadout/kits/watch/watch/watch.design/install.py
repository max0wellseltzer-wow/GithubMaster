"""watch.design: an edit that brings a colour, radius or font size past the design system is told the nearest token.

Why: Max's notes of 2026-12-02 (the shipping video): the design system is what makes a brand look "the same
everywhere you go". index.design finds drift after the fact; this names it at the edit that brings it, while the
session still holds the file, so the fix is one word (var(--brand)) instead of an audit later.
What it adds: watch_design.py, index_design.py (index.design's reader, shared) and hookkit.py in .claude/hooks/; a
PostToolUse hook on Edit, Write and MultiEdit.
Cost every session: 0 bytes at start; on an edit to a style file that writes a raw colour, radius or font size, a scan of
the workspace's style files and ~150 bytes per value named, once per session and file. Silent where no token exists. Measured: not measured.

    python -B install.py <repo>          copies the scripts and hookkit.py to .claude/hooks/, wires the hook
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(settings_merge.find_piece("index.design"), repo, "index_design.py")
    settings_merge.kit(HERE, repo, "watch_design.py", {"PostToolUse": "Edit|Write|MultiEdit"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("watch.design installed")
