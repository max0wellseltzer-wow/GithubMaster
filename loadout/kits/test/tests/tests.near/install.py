"""When a session reads a Python file, tell it once which tests cover that file (quality 40, Q19).

    python <GithubMaster>/loadout/kits/test/tests/tests.near/install.py <repo>
    python install.py --selftest

Copies tests_near.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook on Read. A test is a
tracked test_*.py or *_test.py that imports the read file's module, or is named after it. One line, once per file
per session, and only when a test is found. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "tests_near.py", {"PostToolUse": "Read"})


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
