"""bootstrap - a confidence interval for ANY statistic by resampling, with a block version for autocorrelated data.

How sure are you about a Sharpe ratio, a median, a win rate? The bootstrap answers without formulas: resample
your data with replacement many times, recompute the statistic each time, and the spread of those values is
its uncertainty (percentile CI). For a time series with autocorrelation (returns, regimes), plain resampling
breaks the dependence and UNDERSTATES uncertainty - the circular-block bootstrap resamples contiguous (wrap-around) blocks
instead, giving honest (wider) intervals. Seeded for reproducibility. Pure stdlib.

    from bootstrap import ci, block_ci
    ci(data, stat=mean, level=0.95, n_boot=2000, seed=0)            # iid data
    block_ci(returns, stat=sharpe_like, block=20, level=0.95)        # autocorrelated series
    python bootstrap.py --selftest
"""
from __future__ import annotations

import random
import sys


def _mean(xs):
    return sum(xs) / len(xs)


def _percentile(sorted_vals, q):
    i = q * (len(sorted_vals) - 1)
    lo, hi = int(i), min(int(i) + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (i - lo)


def ci(data, stat=_mean, level: float = 0.95, n_boot: int = 2000, seed: int = 0) -> dict:
    """Percentile bootstrap CI for stat(data), resampling individual points (assumes independence)."""
    if len(data) < 2:
        raise ValueError("need at least 2 observations")
    rng = random.Random(seed)
    n = len(data)
    reps = sorted(stat([data[rng.randrange(n)] for _ in range(n)]) for _ in range(n_boot))
    a = (1 - level) / 2
    return {"estimate": stat(data), "low": _percentile(reps, a), "high": _percentile(reps, 1 - a), "level": level}


def _block_resample(data, block: int, rng) -> list:
    """One circular-block replicate: blocks start anywhere and wrap around the end, so every row is drawn equally
    often (the plain moving-block version under-samples both ends - fixed 2026-10-16, found by max-a1)."""
    n = len(data)
    sample = []
    while len(sample) < n:
        s = rng.randrange(n)
        sample.extend(data[(s + i) % n] for i in range(block))
    return sample[:n]


def block_ci(data, stat=_mean, block: int = 10, level: float = 0.95, n_boot: int = 2000, seed: int = 0) -> dict:
    """Circular-block bootstrap: resample contiguous (wrapping) blocks so autocorrelation survives into each replicate."""
    n = len(data)
    if n < 2 or not 1 <= block <= n:
        raise ValueError("need n >= 2 and 1 <= block <= n")
    rng = random.Random(seed)
    reps = []
    for _ in range(n_boot):
        reps.append(stat(_block_resample(data, block, rng)))
    reps.sort()
    a = (1 - level) / 2
    return {"estimate": stat(data), "low": _percentile(reps, a), "high": _percentile(reps, 1 - a),
            "level": level, "block": block}


def n_for_width(sample, target_width, conf: float = 0.95, stat=_mean, n_boot: int = 2000, seed: int = 0) -> dict:
    """Inverse question (added 2026-10-16): from the CI width you want to the sample size you need.
    Pilot bootstrap width w0 on n0 points, then width ~ w0 * sqrt(n0 / n), so n = ceil(n0 * (w0 / target)^2).
    Assumes iid data and a root-n statistic; for autocorrelated data use block_ci widths and read n as a floor."""
    import math
    if target_width <= 0:
        raise ValueError("target_width must be > 0")
    pilot = ci(sample, stat=stat, level=conf, n_boot=n_boot, seed=seed)
    w0, n0 = pilot["high"] - pilot["low"], len(sample)
    n = max(2, math.ceil(n0 * (w0 / target_width) ** 2)) if w0 > 0 else 2
    return {"n": n, "pilot_width": w0, "n_pilot": n0, "target_width": target_width, "conf": conf}


def _selftest() -> bool:
    ok = {}
    rng = random.Random(1)
    data = [rng.gauss(5, 1) for _ in range(200)]
    r = ci(data, n_boot=1000)
    ok["the 95% CI for the mean contains the true mean (5)"] = (r["low"] < 5 < r["high"])
    small = ci(data[:30], n_boot=1000)
    ok["more data -> a narrower interval"] = ((r["high"] - r["low"]) < (small["high"] - small["low"]))
    ok["deterministic for a given seed"] = (ci(data, n_boot=1000) == r)
    # coverage: across many simulated samples ~95% of intervals should contain the truth
    hits = 0
    trials = 60
    for t in range(trials):
        rr = random.Random(100 + t)
        sample = [rr.gauss(0, 1) for _ in range(40)]
        c = ci(sample, n_boot=400, seed=t)
        hits += c["low"] < 0 < c["high"]
    ok["empirical coverage is near 95% (>= 83% of 60 trials)"] = (hits / trials >= 0.83)
    # autocorrelated series: iid bootstrap understates uncertainty; block bootstrap widens it
    ar, prev = [], 0.0
    for _ in range(400):
        prev = 0.8 * prev + rng.gauss(0, 1)
        ar.append(prev)
    iid = ci(ar, n_boot=800)
    blk = block_ci(ar, block=25, n_boot=800)
    ok["on autocorrelated data the block CI is wider (honest) than the iid CI"] = (
        (blk["high"] - blk["low"]) > 1.5 * (iid["high"] - iid["low"]))
    bad = False
    try:
        ci([1.0])
    except ValueError:
        bad = True
    ok["fewer than 2 observations is rejected"] = bad
    nr = random.Random("bootstrap-ci/selftest")
    plan = n_for_width([nr.gauss(0, 1) for _ in range(100)], 0.2, n_boot=1000)
    got = ci([nr.gauss(0, 1) for _ in range(plan["n"])], n_boot=1000)
    ok["n_for_width: a fresh sample of the planned n gives a CI width within 20% of the target"] = (
        abs((got["high"] - got["low"]) / 0.2 - 1) < 0.2)
    br = random.Random("bootstrap-ci/blocks")
    counts = [0] * 100
    for _ in range(600):
        for i in _block_resample(list(range(100)), 10, br):
            counts[i] += 1
    avg = sum(counts) / 100
    ok["block resample draws every row equally often (ends within 25% of the average, 600 draws, block 10)"] = (
        all(abs(c / avg - 1) < 0.25 for c in (counts[0], counts[1], counts[98], counts[99])))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  coverage {hits}/{trials}; AR(0.8) width iid={iid['high']-iid['low']:.3f} block={blk['high']-blk['low']:.3f}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
