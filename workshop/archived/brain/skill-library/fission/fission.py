"""fission - split one workload into two balanced, independently-viable halves (backs the fission skill).

Reproduction here is binary fission: one cell divides into two complete, viable cells of roughly equal size.
For work/data that means a balanced 2-partition - split items so the two halves carry near-equal load and each
is non-empty (you cannot fission a single indivisible thing into two viable cells, and the tool says so rather
than pretending). Uses longest-processing-time greedy balancing. Pure stdlib.

    from fission import fission
    python fission.py --selftest   # 6/6; a single item is reported as NOT splittable into two viable halves
"""
from __future__ import annotations

import sys


def fission(weights: list[float]) -> dict:
    """Split indices 0..n-1 into two bins with near-equal total weight (greedy LPT). Returns the two bins,
    their sums, the imbalance, and whether BOTH halves are viable (non-empty)."""
    order = sorted(range(len(weights)), key=lambda i: -weights[i])
    a, b, sa, sb = [], [], 0.0, 0.0
    for i in order:
        if sa <= sb:
            a.append(i); sa += weights[i]
        else:
            b.append(i); sb += weights[i]
    return {"a": sorted(a), "b": sorted(b), "sum_a": sa, "sum_b": sb,
            "imbalance": abs(sa - sb), "both_viable": bool(a) and bool(b)}


def _selftest() -> bool:
    ok = {}
    r = fission([3, 1, 1, 2, 2])            # total 9 -> 5/4
    ok["splits into two non-empty halves"] = r["both_viable"]
    ok["load is balanced (imbalance <= 1)"] = (r["imbalance"] <= 1)
    ok["every item lands in exactly one half"] = (sorted(r["a"] + r["b"]) == [0, 1, 2, 3, 4])
    ok["sums add up to the total"] = (r["sum_a"] + r["sum_b"] == 9)
    # a single item cannot fission into two viable cells
    one = fission([5])
    ok["a single item is NOT two-viable (honest)"] = (one["both_viable"] is False)
    ok["deterministic"] = (fission([3, 1, 1, 2, 2]) == r)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  bins: A(sum {r['sum_a']})={r['a']}  B(sum {r['sum_b']})={r['b']}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("fission is a library: from fission import fission")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
