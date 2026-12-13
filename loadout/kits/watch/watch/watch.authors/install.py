"""Who knows what on demand: the author with most current lines per folder, bus factor 1 flagged.

    python <GithubMaster>/loadout/kits/watch/watch/watch.authors/install.py <repo>

Copies watch_authors.py, watch_churn.py (shared git-history helpers) and kits/hookkit.py to .claude/hooks/. Run `python .claude/hooks/watch_authors.py [repo]`. No hook.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "watch_authors.py")
    settings_merge.place(HERE.parent / "watch.churn", repo, "watch_churn.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("watch.authors installed")
