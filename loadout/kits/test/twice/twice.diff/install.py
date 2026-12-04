"""Give a repo's sessions a tool that finds nondeterminism: it runs a command twice and shows what differs.

    python <GithubMaster>/loadout/kits/test/twice/twice.diff/install.py <repo>

Copies twice_diff.py and kits/hookkit.py to .claude/hooks/. No hook: a session runs
`python -S -B .claude/hooks/twice_diff.py [--runs N] -- <command>`. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "twice_diff.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("twice.diff installed")
