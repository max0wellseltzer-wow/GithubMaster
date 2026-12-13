"""A new session is told which tests failed on the last pytest run in this checkout, and how to rerun them first.

    python <GithubMaster>/loadout/kits/test/tests/tests.lastfail/install.py <repo>

Copies tests_lastfail.py and kits/hookkit.py to .claude/hooks/ and adds it as a SessionStart hook (startup, clear,
resume). Silent when pytest left no failures. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "tests_lastfail.py", {"SessionStart": "startup|clear|resume"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tests.lastfail installed")
