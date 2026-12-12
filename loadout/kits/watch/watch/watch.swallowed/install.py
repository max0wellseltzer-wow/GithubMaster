"""At session start, the hooks whose errors hookkit swallowed since the last start are named in one line.

    python <GithubMaster>/loadout/kits/watch/watch/watch.swallowed/install.py <repo>

Copies watch_swallowed.py and kits/hookkit.py to .claude/hooks/ and adds it as a SessionStart hook. Silent when no
hook failed. Run it alone for every logged error. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "watch_swallowed.py", {"SessionStart": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("watch.swallowed installed")
