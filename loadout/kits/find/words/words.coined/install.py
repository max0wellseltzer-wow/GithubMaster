"""Install words_coined.py: lists backticked terms used on 3+ pages that the README Words table does not define.

    python <GithubMaster>/loadout/kits/find/words/words.coined/install.py <repo>

Copies words_coined.py and hookkit.py to .claude/hooks/. Run it on demand. No hook, no tokens. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "words_coined.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("words.coined installed")
