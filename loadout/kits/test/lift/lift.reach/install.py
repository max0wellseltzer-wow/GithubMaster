"""lift.reach: after an edit, runs only the test files that import the edited module, and reports the result.

    python <GithubMaster>/loadout/kits/test/lift/lift.reach/install.py <repo>

PostToolUse on Edit and Write. One ast scan and, when something imports the module, one targeted pytest run per
edit. Silent when nothing imports it. Copies the script and kits/hookkit.py to .claude/hooks/. Stacks on anything.
Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "lift_reach.py", {"PostToolUse": "Edit|Write"}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
