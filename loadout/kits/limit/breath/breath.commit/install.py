"""Install breath_commit.py: after 8 turns with uncommitted changes and no commit, the session is told to commit a savepoint.

    python <GithubMaster>/loadout/kits/limit/breath/breath.commit/install.py <repo>

Adds breath_commit.py as a Stop hook. Does not block; one line of message. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "breath_commit.py", {"Stop": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("breath.commit installed")
