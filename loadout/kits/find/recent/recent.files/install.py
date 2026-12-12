"""Install recent_files.py: a new session is shown the files touched last, and how long ago.

    python <GithubMaster>/loadout/kits/find/recent/recent.files/install.py <repo>

Copies recent_files.py and kits/hookkit.py to .claude/hooks/ and adds it as a SessionStart hook (startup, clear).
One short block, no tokens beyond it. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "recent_files.py", {"SessionStart": "startup|clear"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recent.files installed")
