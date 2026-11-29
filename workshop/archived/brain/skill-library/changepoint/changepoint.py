"""changepoint - find where a series' behavior tips into a new regime (backs the changepoint skill).

Fascination: phase transitions. Water doesn't cool smoothly into ice - at 0C it abruptly reorganizes. Series
do this too: a mean that holds steady and then shifts, a process that changes regime. This finds the single
most likely mean-shift point by the split that most reduces within-segment variance, and reports how much of
the variance that split explains - so a real tipping point is distinguished from noise (a split that explains
little is not a changepoint). Pure stdlib.

    from changepoint import changepoint
    python changepoint.py --selftest   # 7/7; a real shift is located, flat noise reports no changepoint
"""
from __future__ import annotations

import sys


def changepoint(series, min_reduction: float = 0.25) -> dict:
    """Find the index k that best splits the series into two constant-mean segments (minimizes total SSE).
    `variance_reduction` is how much of the original variance the split removes; `detected` is True only if
    that exceeds `min_reduction` (so noise, which no split explains well, is not called a changepoint)."""
    x = [float(v) for v in series]
    N = len(x)
    if N < 4:
        return {"index": None, "detected": False, "variance_reduction": 0.0, "n": N}
    total_mean = sum(x) / N
    sse0 = sum((v - total_mean) ** 2 for v in x)
    best_k, best_sse, bml, bmr = None, None, None, None
    pre_sum, pre_sq = 0.0, 0.0
    for k in range(1, N):
        pre_sum += x[k - 1]
        if k < 2 or k > N - 2:
            continue
        left_n, right_n = k, N - k
        ml = pre_sum / left_n
        mr = (sum(x) - pre_sum) / right_n
        sse = sum((v - ml) ** 2 for v in x[:k]) + sum((v - mr) ** 2 for v in x[k:])
        if best_sse is None or sse < best_sse:
            best_sse, best_k, bml, bmr = sse, k, ml, mr
    reduction = 1 - best_sse / sse0 if sse0 > 0 else 0.0
    return {"index": best_k, "left_mean": round(bml, 4), "right_mean": round(bmr, 4),
            "variance_reduction": round(reduction, 4), "detected": reduction >= min_reduction, "n": N}


def min_detectable_shift(n_before, n_after, sigma, alpha: float = 0.05, power: float = 0.8) -> float:
    """Inverse question (added 2026-10-16): not "is there a break?" but "how big a break could hide in data this size?".
    The smallest mean shift a two-sided known-sigma two-sample test, told WHERE the break is, detects with
    probability `power` at level `alpha`: (z_{1-alpha/2} + z_power) * sigma * sqrt(1/n_before + 1/n_after).
    Not knowing the location only makes detection harder, so any shift below this can hide."""
    from statistics import NormalDist
    if n_before < 1 or n_after < 1 or sigma < 0 or not (0 < alpha < 1) or not (0 < power < 1):
        raise ValueError("need n_before, n_after >= 1, sigma >= 0, 0 < alpha < 1, 0 < power < 1")
    z = NormalDist().inv_cdf
    return (z(1 - alpha / 2) + z(power)) * sigma * (1 / n_before + 1 / n_after) ** 0.5


def _mds_detection_rate(shift, n_before, n_after, sigma, alpha, trials, rng):
    from statistics import NormalDist
    crit, se, hits = NormalDist().inv_cdf(1 - alpha / 2), sigma * (1 / n_before + 1 / n_after) ** 0.5, 0
    for _ in range(trials):
        a = sum(rng.gauss(0, sigma) for _ in range(n_before)) / n_before
        b = sum(rng.gauss(shift, sigma) for _ in range(n_after)) / n_after
        hits += abs(b - a) / se > crit
    return hits / trials


def _lcg(seed):
    s = {"v": seed & 0x7FFFFFFF}

    def g():
        s["v"] = (1103515245 * s["v"] + 12345) & 0x7FFFFFFF
        return s["v"] / 0x7FFFFFFF - 0.5
    return g


def _selftest() -> bool:
    ok = {}
    g = _lcg(1)
    # a clean level shift at index 50
    shift = [0.3 * g() for _ in range(50)] + [10 + 0.3 * g() for _ in range(50)]
    r = changepoint(shift)
    ok["locates the shift near index 50"] = (r["detected"] and 45 <= r["index"] <= 55)
    ok["recovers the two levels (~0 then ~10)"] = (abs(r["left_mean"]) < 1 and abs(r["right_mean"] - 10) < 1)
    ok["the split explains most of the variance"] = (r["variance_reduction"] > 0.8)
    # flat noise: no real changepoint
    flat = [0.3 * g() for _ in range(100)]
    rf = changepoint(flat)
    ok["flat noise is NOT called a changepoint"] = (rf["detected"] is False)
    ok["flat noise explains little variance"] = (rf["variance_reduction"] < 0.25)
    # too short -> reported, not guessed
    ok["too-short series reports no changepoint"] = (changepoint([1, 2])["detected"] is False)
    import random
    mds = min_detectable_shift(60, 40, 1.0)
    rate = _mds_detection_rate(mds, 60, 40, 1.0, 0.05, 600, random.Random("changepoint/selftest"))
    ok["min_detectable_shift: simulated detection rate at the returned shift ~ power 0.8 (+-0.06)"] = abs(rate - 0.8) < 0.06
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  shift @ {r['index']} (reduction {r['variance_reduction']}); flat reduction {rf['variance_reduction']}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("changepoint is a library: from changepoint import changepoint")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
