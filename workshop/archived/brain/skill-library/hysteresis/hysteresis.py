"""hysteresis - a gate whose state depends on its HISTORY, not just the current input (backs hysteresis).

Fascination: hysteresis (a Schmitt trigger, a thermostat, magnetization). A system with hysteresis switches ON
at a high threshold and OFF at a lower one, so the same input value can leave it in either state depending on
which way it was moving - and crucially it does NOT chatter when the input hovers near a single threshold. That
path-dependence is the feature: it debounces noisy signals and prevents flapping alerts. Pure stdlib.

    from hysteresis import HysteresisGate, run
    python hysteresis.py --selftest   # 6/6; the same input gives different output by history; no chatter
"""
from __future__ import annotations

import sys


class HysteresisGate:
    """Two-threshold latch. Turns ON only when x rises above `high`; turns OFF only when x falls below `low`.
    Between the thresholds it HOLDS its state - that gap is the hysteresis band that kills chatter."""

    def __init__(self, low: float, high: float, start: bool = False):
        if not low < high:
            raise ValueError("need low < high")
        self.low, self.high, self.state = low, high, start

    def update(self, x) -> bool:
        if self.state and x < self.low:
            self.state = False
        elif not self.state and x > self.high:
            self.state = True
        return self.state


def run(gate: HysteresisGate, series) -> list:
    return [gate.update(x) for x in series]


def _selftest() -> bool:
    ok = {}
    g = HysteresisGate(low=3, high=7, start=False)
    states = run(g, [0, 5, 8, 5, 2, 5, 8])
    # at the two x=5 points (indices 1 and 3) the state differs: F before rising past 7, T after
    ok["same input, different output by history (path-dependence)"] = (states[1] is False and states[3] is True)
    ok["turns ON only above the high threshold"] = (states[2] is True)             # x=8
    ok["turns OFF only below the low threshold"] = (states[4] is False)            # x=2
    ok["holds state between the thresholds"] = (states[3] is True and states[5] is False)
    # a signal oscillating strictly inside the band never flips (no chatter)
    g2 = HysteresisGate(3, 7, start=False)
    ok["a signal inside the band does not chatter"] = (not any(run(g2, [6, 4, 6, 4, 6, 4, 6])))
    # rejects an invalid band
    bad = False
    try:
        HysteresisGate(7, 3)
    except ValueError:
        bad = True
    ok["rejects low >= high"] = bad
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  states for [0,5,8,5,2,5,8] = {states}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("hysteresis is a library: from hysteresis import HysteresisGate, run")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
