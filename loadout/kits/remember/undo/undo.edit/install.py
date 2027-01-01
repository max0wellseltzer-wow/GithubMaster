"""Copies a file aside before every Write or Edit, so the owner can put the previous bytes back, and undo the undo.

    python <GithubMaster>/loadout/kits/remember/undo/undo.edit/install.py <repo>
    python install.py --selftest

PreToolUse Write|Edit|MultiEdit saves the last 50. Tool: undo_edit.py list | last | <n>. Copies the script and kits/hookkit.py to
.claude/hooks/. State lives in the git folder, never tracked. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "undo_edit.py", {"PreToolUse": "Write|Edit|MultiEdit"}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
