"""A new session is told which commits arrived since the last session in this checkout ended, and their files.

    python <GithubMaster>/loadout/kits/watch/watch/watch.since/install.py <repo>

Copies watch_since.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook (remembers HEAD) and a
SessionStart hook (names what came since, once). No tokens unless something arrived. Stacks on anything.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "watch_since.py", {"Stop": "", "SessionStart": "startup|resume|clear"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("watch.since installed")
