"""A new session is told which TODO, FIXME, XXX or HACK lines the last 10 commits added.

    python <GithubMaster>/loadout/kits/watch/watch/watch.todos/install.py <repo>

Copies watch_todos.py and kits/hookkit.py to .claude/hooks/ and adds it as a SessionStart hook (startup|clear).
Silent when nothing was added. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "watch_todos.py", {"SessionStart": "startup|clear"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("watch.todos installed")
