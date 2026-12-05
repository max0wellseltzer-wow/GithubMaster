"""Copies a file aside before every Write or Edit, so the owner can put the previous bytes back, and undo the undo.

    python <GithubMaster>/loadout/kits/remember/undo/undo.edit/install.py <repo>

PreToolUse Write|Edit|MultiEdit saves the last 50. Tool: undo_edit.py list | last | <n>. Copies the script and kits/hookkit.py to
.claude/hooks/. State lives in the git folder, never tracked. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "undo_edit.py", {"PreToolUse": "Write|Edit|MultiEdit"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("undo.edit installed")
