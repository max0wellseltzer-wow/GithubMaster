"""titration - find the input level where a response crosses a target: the tipping dose (backs titration).

Fascination: titration. A chemist adds reagent drop by drop and nothing seems to happen - until, at the
equivalence point, one more drop flips the indicator. The useful abstraction is a search for the THRESHOLD
input: the dose/load/parameter at which a monotone response crosses a target (the minimum effective dose, the
breaking load, the price that tips demand). Given a response function monotone over a bracket, this binary-
searches the crossing efficiently. Pure stdlib.

    from titration import find_threshold
    python titration.py --selftest   # 6/6; finds a step's location and a sigmoid's crossing; rejects an unbracketed target
"""
from __future__ import annotations

import math
import sys


def find_threshold(response, lo: float, hi: float, target: float, tol: float = 1e-6, max_iter: int = 200) -> dict:
    """Binary-search the x in [lo, hi] where response(x) crosses `target`. `response` must be monotone over the
    bracket and the target must be bracketed (response(lo) and response(hi) on opposite sides). Returns the
    threshold, or found=False if the target isn't bracketed."""
    flo = response(lo) - target
    fhi = response(hi) - target
    if flo == 0:
        return {"found": True, "threshold": lo, "iters": 0}
    if fhi == 0:
        return {"found": True, "threshold": hi, "iters": 0}
    if flo * fhi > 0:
        return {"found": False, "reason": "target not bracketed by [lo, hi]"}
    for i in range(max_iter):
        mid = (lo + hi) / 2
        fmid = response(mid) - target
        if abs(fmid) < tol or (hi - lo) / 2 < tol:
            return {"found": True, "threshold": round(mid, 6), "iters": i + 1}
        if flo * fmid <= 0:
            hi = mid
        else:
            lo, flo = mid, fmid
    return {"found": True, "threshold": round((lo + hi) / 2, 6), "iters": max_iter}


def _selftest() -> bool:
    ok = {}
    # a sharp step response flips at x = 7
    step = lambda x: 1.0 if x >= 7 else 0.0     # noqa: E731
    r = find_threshold(step, 0, 10, target=0.5)
    ok["locates a step's threshold (~7)"] = (r["found"] and abs(r["threshold"] - 7) < 1e-3)
    # a sigmoid crossing 0.5 at x = 5
    sig = lambda x: 1 / (1 + math.exp(-(x - 5)))  # noqa: E731
    rs = find_threshold(sig, -10, 20, target=0.5)
    ok["locates a sigmoid's half-max (~5)"] = (abs(rs["threshold"] - 5) < 1e-3)
    # a monotone line y = 2x crossing 10 at x = 5
    rl = find_threshold(lambda x: 2 * x, 0, 20, target=10)
    ok["locates a linear crossing (~5)"] = (abs(rl["threshold"] - 5) < 1e-4)
    ok["converges quickly (binary search)"] = (rl["iters"] < 60)
    # an unbracketed target is rejected, not guessed
    ru = find_threshold(lambda x: x, 0, 10, target=50)
    ok["an unbracketed target is rejected"] = (ru["found"] is False)
    # a decreasing response works too (demand falling through a price)
    rd = find_threshold(lambda x: 100 - 10 * x, 0, 20, target=0)
    ok["works on a decreasing response"] = (abs(rd["threshold"] - 10) < 1e-4)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("titration is a library: from titration import find_threshold")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
