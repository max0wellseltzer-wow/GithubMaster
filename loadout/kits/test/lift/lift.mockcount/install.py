"""lift.mockcount: warns when a test edit has three more mock calls than asserts (lift_mockcount.py).

    python <GithubMaster>/loadout/kits/test/lift/lift.mockcount/install.py <repo>

PostToolUse on Edit and Write. One process per edit; silent unless it warns. Copies the script and kits/hookkit.py to
.claude/hooks/. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "lift_mockcount.py", {"PostToolUse": "Edit|Write"}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
