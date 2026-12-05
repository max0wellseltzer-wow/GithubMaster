"""Hotspot report on demand: which files change most often and are biggest. No hook, no tokens until asked.

    python <GithubMaster>/loadout/kits/watch/watch/watch.churn/install.py <repo>

Copies watch_churn.py and kits/hookkit.py to .claude/hooks/. Run `python .claude/hooks/watch_churn.py [repo] [--days 90]`.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "watch_churn.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("watch.churn installed")
