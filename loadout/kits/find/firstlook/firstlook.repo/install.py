"""Install firstlook_repo.py: one-screen orientation for a newcomer to any repo.

    python <GithubMaster>/loadout/kits/find/firstlook/firstlook.repo/install.py <repo>

Copies firstlook_repo.py and hookkit.py to .claude/hooks/. Run it on demand: python -S -B .claude/hooks/firstlook_repo.py <repo>. No hook. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "firstlook_repo.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("firstlook.repo installed")
