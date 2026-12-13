"""Install orphans_unref.py: lists tracked code and notes that no other tracked file names.

    python <GithubMaster>/loadout/kits/find/orphans/orphans.unref/install.py <repo>

Copies orphans_unref.py and hookkit.py to .claude/hooks/. Run it on demand. No hook, no tokens. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "orphans_unref.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("orphans.unref installed")
