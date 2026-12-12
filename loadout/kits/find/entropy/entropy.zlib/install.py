"""Install entropy_zlib.py: flags generated, minified and data files a session should not read whole.

    python <GithubMaster>/loadout/kits/find/entropy/entropy.zlib/install.py <repo>

Copies entropy_zlib.py and hookkit.py to .claude/hooks/. Run it on demand. No hook, no tokens. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "entropy_zlib.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("entropy.zlib installed")
