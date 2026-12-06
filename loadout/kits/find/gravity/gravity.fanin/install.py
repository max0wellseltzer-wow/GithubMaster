"""Install gravity_fanin.py: ranks code files by how many other files import them.

    python <GithubMaster>/loadout/kits/find/gravity/gravity.fanin/install.py <repo>

Copies gravity_fanin.py and hookkit.py to .claude/hooks/. Run it on demand: python -S -B .claude/hooks/gravity_fanin.py. No hook, no tokens. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "gravity_fanin.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("gravity.fanin installed")
