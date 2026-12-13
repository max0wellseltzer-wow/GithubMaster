"""A session whose last replies keep apologizing or agreeing is sent back once to change approach instead.

    python <GithubMaster>/loadout/kits/watch/watch/watch.selfmood/install.py <repo>

Copies watch_selfmood.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook. watch.mood's other
side: that one reads the owner, this one the session. No tokens unless it blocks, and then once. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "watch_selfmood.py", {"Stop": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("watch.selfmood installed")
