"""osmosis - let a quantity flow across compartments until concentrations equalize (backs the osmosis skill).

Fascination: osmosis. Across a permeable membrane, solvent flows from low to high concentration until the two
sides equalize - a system finding balance on its own, conserving the total. As a tool that is a conservative
load/pressure balancer: given amounts in several compartments, move quantity from fuller to emptier each step
at a bounded rate until they level off, never creating or destroying any (the total is conserved exactly).
Pure stdlib.

    from osmosis import equalize
    python osmosis.py --selftest   # 6/6; [10,0,0,0,0] levels to [2,2,2,2,2]; total always conserved
"""
from __future__ import annotations

import sys


def equalize(amounts, rate: float = 0.5, steps: int = 500, tol: float = 1e-9) -> dict:
    """Relax `amounts` toward equal concentration: each step every compartment moves a fraction `rate` of the
    way to the global mean. Conserves the total exactly (the inflows and outflows cancel). rate=1 equalizes in
    one step; 0<rate<1 approaches monotonically. Returns the final amounts, steps taken, and the total."""
    a = [float(v) for v in amounts]
    n = len(a)
    if n == 0:
        return {"final": [], "steps": 0, "converged": True, "total": 0.0}
    total0 = sum(a)
    for s in range(steps):
        mean = sum(a) / n
        if max(abs(v - mean) for v in a) < tol:
            return {"final": a, "steps": s, "converged": True, "total": sum(a)}
        a = [v + rate * (mean - v) for v in a]
    mean = sum(a) / n
    return {"final": a, "steps": steps, "converged": max(abs(v - mean) for v in a) < tol,
            "total": sum(a), "total0": total0}


def _selftest() -> bool:
    ok = {}
    r = equalize([10, 0, 0, 0, 0], rate=0.5)
    ok["concentration equalizes to the mean (2 each)"] = all(abs(v - 2.0) < 1e-6 for v in r["final"])
    ok["the total is conserved"] = (abs(r["total"] - 10.0) < 1e-9)
    ok["it converges"] = (r["converged"] is True)
    # rate = 1 levels in a single step
    r1 = equalize([8, 0], rate=1.0)
    ok["rate=1 equalizes in one step"] = (r1["final"] == [4.0, 4.0] and r1["steps"] == 1)
    # a slow rate approaches monotonically without overshoot (the high stays >= mean throughout)
    slow = equalize([10, 0], rate=0.1, steps=3)
    ok["a slow rate approaches without overshoot"] = (slow["final"][0] >= 5.0 and slow["final"][1] <= 5.0)
    # already balanced -> no change, converges immediately
    rb = equalize([3, 3, 3], rate=0.5)
    ok["an already-balanced system is left alone"] = (rb["steps"] == 0 and rb["final"] == [3.0, 3.0, 3.0])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("osmosis is a library: from osmosis import equalize")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
