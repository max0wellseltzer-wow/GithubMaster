"""lift.softgap: at Stop, a soft word with no test result beside it sends the session back once to name the gap.

    python -B install.py <repo>          copies lift_softgap.py and hookkit.py to .claude/hooks/, wires Stop
    python -B install.py --selftest      the hook's own selftest

Card 066 (test/lift; Controlled Fire's soft-gap prohibition). Nearest neighbour: lift.numbers (the same Stop, judging
numbers); the delta: the words "should work", "essentially", "to a good approximation" and a few like them. Why: a gap
hidden behind a soft word reads as a result. At most one prompt a session, as the card's floor asks. Cost every session:
0 at start; one script run at Stop. Measured: not measured (the card's kill test, whether reports get longer and no
more right, has not been run).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "lift_softgap.py", {"Stop": ""}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
