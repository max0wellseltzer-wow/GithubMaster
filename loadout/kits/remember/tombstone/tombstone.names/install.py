"""Warns, without refusing, when a Write recreates a file that git history shows was deleted.

    python <GithubMaster>/loadout/kits/remember/tombstone/tombstone.names/install.py <repo>

PreToolUse Write adds context, once per path per session. Tool: tombstone_names.py lists the newest 20 deleted files. Copies the script and kits/hookkit.py to
.claude/hooks/. State lives in the git folder, never tracked. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "tombstone_names.py", {"PreToolUse": "Write"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tombstone.names installed")
