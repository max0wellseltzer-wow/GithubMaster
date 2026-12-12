"""rank_stats - average ranks, Pearson, Spearman and Kendall tau-b, pure stdlib (backs the rank-stats skill).

Split out of ic-decay/ic_decay.py (rank, pearson, spearman - the canonical semantics) and
copula-dependence/copula_dep.py (Knight's O(n log n) Kendall tau-b).

    from rank_stats import rank, pearson, spearman, kendall_tau_b
    rank([3, 1, 3])              # [2.5, 1.0, 2.5]  1-based; ties share the mean of the ranks they span
    pearson(x, y)                # None if n < 3 or either input is constant
    spearman(x, y)               # pearson of average ranks (same None rules)
    kendall_tau_b(x, y)          # tau-b with ties; None if n < 2 or either input is constant
    python rank_stats.py --selftest

Length mismatch raises ValueError. Inputs are used as given: filter NaN first (NaN breaks sorting).
"""
from __future__ import annotations

import math
import sys


def rank(xs):
    """Average ranks (1-based); ties share the mean of the ranks they span."""
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def _has_nan(*seqs):
    """NaN has no order and no mean: a correlation over it is undefined (None), never nan or a shuffled rank."""
    return any(isinstance(v, float) and v != v for seq in seqs for v in seq)


def pearson(x, y):
    n = len(x)
    if n != len(y):
        raise ValueError(f"length mismatch: {n} vs {len(y)}")
    if n < 3 or _has_nan(x, y):
        return None
    mx, my = sum(x) / n, sum(y) / n
    sxy = sxx = syy = 0.0
    for a, b in zip(x, y):
        da, db = a - mx, b - my
        sxy += da * db
        sxx += da * da
        syy += db * db
    if sxx <= 0 or syy <= 0:
        return None                      # a constant input has no correlation
    return sxy / math.sqrt(sxx * syy)


def spearman(x, y):
    if len(x) != len(y):
        raise ValueError(f"length mismatch: {len(x)} vs {len(y)}")
    if _has_nan(x, y):
        return None
    return pearson(rank(x), rank(y))


def _tie_pairs(sorted_vals):
    tot, run = 0, 1
    for a, b in zip(sorted_vals, sorted_vals[1:]):
        if a == b:
            run += 1
        else:
            tot += run * (run - 1) // 2
            run = 1
    return tot + run * (run - 1) // 2


def kendall_tau_b(x, y):
    """Kendall tau-b by Knight's O(n log n) merge-sort algorithm (ties in x, y and joint ties handled).
    None when undefined (n < 2 or a constant series)."""
    n = len(x)
    if n != len(y):
        raise ValueError(f"length mismatch: {n} vs {len(y)}")
    if _has_nan(x, y):
        return None
    pairs = sorted(zip(x, y))
    n0 = n * (n - 1) // 2
    n1 = _tie_pairs([p[0] for p in pairs])
    n3 = _tie_pairs(pairs)
    ys = [p[1] for p in pairs]
    swaps = 0
    width = 1
    buf = ys[:]
    while width < n:                                     # bottom-up merge sort counting strict inversions
        out = []
        for lo in range(0, n, 2 * width):
            mid, hi = min(lo + width, n), min(lo + 2 * width, n)
            i, j = lo, mid
            while i < mid and j < hi:
                if buf[j] < buf[i]:
                    out.append(buf[j]); swaps += mid - i; j += 1
                else:
                    out.append(buf[i]); i += 1
            out.extend(buf[i:mid]); out.extend(buf[j:hi])
        buf = out
        width *= 2
    n2 = _tie_pairs(buf)
    denom = math.sqrt((n0 - n1) * (n0 - n2))
    if denom == 0:
        return None
    return (n0 - n1 - n2 + n3 - 2 * swaps) / denom


def _selftest() -> bool:
    import itertools
    import random
    ok = []

    def check(desc, cond):
        ok.append(bool(cond))
        print(("PASS " if cond else "FAIL ") + desc)

    rng = random.Random(5)
    xs = [rng.choice([1, 2, 2, 3, 5, 5, 5, 8]) for _ in range(40)]
    brute = [1 + sum(v < a for v in xs) + (sum(v == a for v in xs) - 1) / 2.0 for a in xs]
    check("average ranks with ties match brute force (40 values, heavy ties)", rank(xs) == brute)
    x = [rng.gauss(0, 1) for _ in range(60)]
    y = [a ** 3 + 0.01 * rng.gauss(0, 1) for a in x]
    check("monotone cubic: spearman %.4f ~ 1, pearson %.4f < spearman" % (spearman(x, y), pearson(x, y)),
          spearman(x, y) > 0.99 and pearson(x, y) < spearman(x, y))
    check("perfect inverse: pearson = spearman = tau = -1",
          abs(pearson([1, 2, 3, 4], [8, 6, 4, 2]) + 1) < 1e-15 and spearman([1, 2, 3, 4], [9, 7, 5, 1]) == -1.0
          and kendall_tau_b([1, 2, 3, 4], [9, 7, 5, 1]) == -1.0)
    a = [rng.choice(range(6)) for _ in range(30)]
    b = [rng.choice(range(5)) for _ in range(30)]
    s = tx = ty = 0
    for i, j in itertools.combinations(range(30), 2):
        dx, dy = a[i] - a[j], b[i] - b[j]
        tx += dx == 0
        ty += dy == 0
        s += (dx > 0) - (dx < 0) if dy > 0 else ((dx < 0) - (dx > 0) if dy < 0 else 0)
    n0 = 30 * 29 // 2
    ref = s / math.sqrt((n0 - tx) * (n0 - ty))
    check("Kendall tau-b (O(n log n)) matches the O(n^2) definition with ties (%.6f vs %.6f)"
          % (kendall_tau_b(a, b), ref), abs(kendall_tau_b(a, b) - ref) < 1e-12)
    check("planted constant series -> None from pearson, spearman and kendall (not a crash, not 0)",
          pearson([1, 1, 1, 1], [1, 2, 3, 4]) is None and spearman([2, 2, 2], [1, 2, 3]) is None
          and kendall_tau_b([3, 3, 3], [1, 2, 3]) is None)
    check("n < 3 -> None for pearson/spearman", pearson([1, 2], [2, 1]) is None and spearman([1], [1]) is None)
    try:
        spearman([1, 2, 3], [1, 2])
        raised = False
    except ValueError:
        raised = True
    check("planted length mismatch raises ValueError", raised)
    nan = float("nan")
    check("a NaN input -> None (not nan, not a rank-shuffled number) for all three",
          pearson([1, nan, 3, 4], [1, 2, 3, 5]) is None and spearman([1, 2, 3, 4], [4, nan, 2, 1]) is None
          and kendall_tau_b([nan, 2, 3, 4], [1, 2, 3, 4]) is None)
    print("  %d/%d checks passed" % (sum(ok), len(ok)))
    return all(ok)


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
