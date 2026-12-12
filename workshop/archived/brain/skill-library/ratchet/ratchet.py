"""ratchet - let a value move one direction only; reject any attempt to go backward (backs the ratchet skill).

Fascination: a mechanical ratchet (and the biological ones that walk molecules along a track). A pawl lets the
wheel turn one way and locks against the other, so progress accumulates and never slips back. Lots of state
should behave exactly so: a version number, a high-water mark, a monotonic clock, a decision counter, a
migration level - each must only advance, and a regression is a bug to catch, not silently accept. Pure stdlib.

    from ratchet import Ratchet
    python ratchet.py --selftest   # 6/6; an up-ratchet accepts increases, rejects regressions, holds the max
"""
from __future__ import annotations

import sys


class Ratchet:
    """A value that advances one way only. direction 'up' accepts strictly larger values (keeps the max);
    'down' accepts strictly smaller (keeps the min). A disallowed move is rejected and counted, never applied."""

    def __init__(self, direction: str = "up", start=None):
        if direction not in ("up", "down"):
            raise ValueError("direction must be 'up' or 'down'")
        self.dir = direction
        self.value = start
        self.rejected = 0

    def advance(self, x) -> bool:
        if self.value is None:
            self.value = x
            return True
        forward = x > self.value if self.dir == "up" else x < self.value
        if forward:
            self.value = x
            return True
        self.rejected += 1
        return False


def _selftest() -> bool:
    ok = {}
    r = Ratchet("up")
    results = [r.advance(x) for x in (1, 5, 3, 7, 2)]
    ok["up-ratchet accepts increases, rejects regressions"] = (results == [True, True, False, True, False])
    ok["it holds the high-water mark"] = (r.value == 7)
    ok["it counts the rejected regressions"] = (r.rejected == 2)
    # down ratchet
    d = Ratchet("down")
    [d.advance(x) for x in (10, 5, 8, 3)]
    ok["down-ratchet keeps the minimum"] = (d.value == 3)
    # equal value is not 'forward' -> rejected (strict monotonicity)
    e = Ratchet("up", start=5)
    ok["an equal value is rejected (strict)"] = (e.advance(5) is False and e.value == 5)
    # invalid direction rejected
    bad = False
    try:
        Ratchet("sideways")
    except ValueError:
        bad = True
    ok["an invalid direction is rejected"] = bad
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("ratchet is a library: from ratchet import Ratchet")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
