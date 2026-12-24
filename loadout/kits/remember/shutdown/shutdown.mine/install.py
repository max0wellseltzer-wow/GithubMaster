"""At Stop, mine the session's own transcript for owed work and send the session back once with a list.

    python <GithubMaster>/loadout/kits/remember/shutdown/shutdown.mine/install.py <repo>

Reads the transcript's tail for promises, items waiting on the owner and denials, plus uncommitted files and
unpushed commits, and blocks once per distinct set. What it scans and when it stays silent: shutdown_mine.py's
docstring. Copies the script and kits/hookkit.py to .claude/hooks/. Stacks on anything. Safe to run again.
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
