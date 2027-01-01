"""A new session is told which tests failed on the last pytest run in this checkout, and how to rerun them first.

    python <GithubMaster>/loadout/kits/test/tests/tests.lastfail/install.py <repo>
    python install.py --selftest

Copies tests_lastfail.py and kits/hookkit.py to .claude/hooks/ and adds it as a SessionStart hook (startup, clear,
resume). Silent when pytest left no failures. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "tests_lastfail.py", {"SessionStart": "startup|clear|resume"})


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
