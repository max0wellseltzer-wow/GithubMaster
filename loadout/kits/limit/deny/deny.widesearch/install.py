"""deny.widesearch: refuses a Grep or Glob that would return over 200 hits, and says how many it counted.

    python -B install.py <repo>

Card 230, bred from deny.base x reads.fence. The hook is deny_widesearch.py beside this file, built on
loadout/kits/hookkit.py; its selftest is the proof (python -B deny_widesearch.py --selftest). Adds one PreToolUse hook on
Grep|Glob. Changes what the session reads, never what runs. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "deny_widesearch.py", {"PreToolUse": "Grep|Glob"}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
