"""At Stop, read the session's last reply for promised work not done and send the session back, once a session.

    python <GithubMaster>/loadout/kits/remember/shutdown/shutdown.mine/install.py <repo>

What counts as a promise and when it stays silent: shutdown_mine.py's docstring. Copies the script and kits/hookkit.py to .claude/hooks/. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "shutdown_mine.py", {'Stop': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("shutdown.mine installed")
