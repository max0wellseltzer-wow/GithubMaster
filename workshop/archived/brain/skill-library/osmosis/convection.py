"""convection - redistribute a quantity along LOCAL gradients, propagating at finite speed (part of the osmosis skill).

Fascination: convection. Heat moves through a fluid not instantly but by local exchange between neighbors -
warmth spreads to the cell next to it, then the next, so a disturbance travels at finite speed and a profile
smooths from the inside out. That LOCALITY is the distinction from osmosis (which equalizes everything to the
global mean at once): convection is nearest-neighbor relaxation, conserving the total, information rippling
outward one cell per step. Great for smoothing a profile, blurring an array, or modeling gradual local mixing.
Pure stdlib.

    from convection import step, relax
    python convection.py --selftest   # 6/6; a spike spreads to neighbors first (ends lag); total conserved; flattens
"""
from __future__ import annotations

import sys


def step(cells, rate: float = 0.2) -> list:
    """One nearest-neighbor relaxation: each cell moves toward its neighbors by `rate` times the local gradient.
    Reflective boundaries (edges exchange only inward), so the total is conserved exactly."""
    n = len(cells)
    if n < 2:
        return list(cells)
    out = list(cells)
    for i in range(n):
        left = cells[i - 1] if i > 0 else cells[i]
        right = cells[i + 1] if i < n - 1 else cells[i]
        out[i] = cells[i] + rate * ((left - cells[i]) + (right - cells[i]))
    return out


def relax(cells, rate: float = 0.2, steps: int = 200) -> list:
    c = list(cells)
    for _ in range(steps):
        c = step(c, rate)
    return c


def _selftest() -> bool:
    ok = {}
    spike = [0, 0, 10, 0, 0]
    one = step(spike, rate=0.2)
    ok["a spike spreads to its immediate neighbors"] = (one[1] > 0 and one[3] > 0 and one[2] < 10)
    ok["info has NOT yet reached the far ends (finite speed)"] = (one[0] == 0 and one[4] == 0)
    ok["one step conserves the total"] = (abs(sum(one) - 10) < 1e-9)
    flat = relax(spike, rate=0.2, steps=500)
    ok["it eventually flattens to the mean (2 each)"] = all(abs(v - 2.0) < 1e-6 for v in flat)
    ok["the total is conserved after relaxing"] = (abs(sum(flat) - 10) < 1e-9)
    # contrast with osmosis: convection needs several steps to move mass to the ends (not instant)
    few = relax(spike, rate=0.2, steps=1)
    ok["after one step the ends still lag the center"] = (few[0] < few[2])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("convection is a library: from convection import step, relax")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
