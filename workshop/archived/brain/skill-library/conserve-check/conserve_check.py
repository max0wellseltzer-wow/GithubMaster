"""conserve_check - prove a transformation conserves the quantities it must (backs the conserve-check skill).

Fascination: Noether's theorem and conservation laws. Every trustworthy transformation has quantities it must
NOT change - a refactor preserves behavior, an ETL step preserves the row count and the total, a sort preserves
the multiset. Bugs are usually a conserved quantity quietly violated (a row dropped, a total drifting by a
rounding error, a category vanishing). This takes a 'before' and 'after' state and a set of named conserved
quantities, and proves each survived - naming any that did not. Pure stdlib.

    from conserve_check import conserves
    python conserve_check.py --selftest   # 6/6; a dropped row / changed total is caught and named
"""
from __future__ import annotations

import sys


def conserves(before, after, quantities: dict, tol: float = 1e-9) -> dict:
    """quantities: {name: fn(state) -> number}. A transformation conserves `name` iff fn(before) == fn(after)
    within tol. Returns per-quantity before/after/conserved, the overall verdict, and the violated names."""
    report = {}
    for name, fn in quantities.items():
        b, a = fn(before), fn(after)
        report[name] = {"before": b, "after": a, "delta": a - b, "conserved": abs(a - b) <= tol}
    violated = [n for n, r in report.items() if not r["conserved"]]
    return {"all_conserved": not violated, "violated": violated, "quantities": report}


def _selftest() -> bool:
    ok = {}
    Q = {"count": len, "sum": sum, "max": max}
    # a permutation (e.g. a sort or reorder) conserves everything
    r = conserves([1, 2, 3, 4], [4, 1, 3, 2], Q)
    ok["a permutation conserves count/sum/max"] = (r["all_conserved"] is True)
    # a dropped element violates count and sum (and maybe max)
    r2 = conserves([1, 2, 3, 4], [1, 2, 3], Q)
    ok["a dropped element is caught"] = (r2["all_conserved"] is False)
    ok["it names count and sum as violated"] = ("count" in r2["violated"] and "sum" in r2["violated"])
    # a rounding drift in the total is caught even when count is fine
    r3 = conserves([1.0, 2.0], [1.0, 2.0001], {"sum": sum, "count": len})
    ok["a tiny total drift is caught; count still conserved"] = (
        r3["violated"] == ["sum"] and r3["quantities"]["count"]["conserved"])
    # tol lets a legitimately negligible change pass
    r4 = conserves([1.0], [1.0 + 1e-12], {"sum": sum}, tol=1e-9)
    ok["within-tolerance change is accepted"] = (r4["all_conserved"] is True)
    # a transform that should conserve a multiset but silently dedups is caught via a set-size quantity
    r5 = conserves([1, 1, 2], [1, 2], {"multiset_size": len})
    ok["a silent dedup is caught by a count quantity"] = (r5["all_conserved"] is False)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("conserve_check is a library: from conserve_check import conserves")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
