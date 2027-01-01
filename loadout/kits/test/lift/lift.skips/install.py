"""lift.skips: at Stop, says when skip and xfail marks rose since the last run (card 293; bred from tests.syntax x five-bin-test-triage).

    python -B install.py <repo>          copies lift_skips.py and hookkit.py to .claude/hooks/, wires the Stop hook

The script's own selftest is the proof: python -B lift_skips.py --selftest. Cost every session: one hook run at Stop;
0 bytes out when the count is not up. Measured: not measured.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "lift_skips.py", {"Stop": ""}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
