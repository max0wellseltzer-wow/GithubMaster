"""sharpe_diff - is strategy A's Sharpe really higher than B's, or is the gap noise? (backs the sharpe-diff skill)

Two tests on PAIRED returns (same dates):
  * jobson_korkie: Jobson-Korkie z-test with Memmel's (2003) correction. Var(SR1 - SR2) =
    [2 - 2*rho + 0.5*(SR1^2 + SR2^2 - 2*SR1*SR2*rho^2)] / n. Uses the correlation between the strategies,
    so two highly correlated variants of one idea get a much tighter test than two unrelated strategies.
    Assumes iid normal-ish returns.
  * bootstrap_diff: paired circular block bootstrap CI for SR1 - SR2 (keeps the cross-correlation and some
    autocorrelation; no normality assumption). Slower; use it for fat tails or serial correlation.

Sharpes are per-period (not annualized).

    from sharpe_diff import sharpe, jobson_korkie, bootstrap_diff
    jobson_korkie(a, b)            # -> {sr_a, sr_b, diff, rho, se, z, p}
    bootstrap_diff(a, b, block=10) # -> {diff, lo, hi, p_le_0}
    python sharpe_diff.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from statistics import NormalDist, fmean, pstdev


def sharpe(r):
    s = pstdev(r)
    return fmean(r) / s if s > 0 else 0.0


def _check(a, b):
    if len(a) != len(b):
        raise ValueError("strategies must be paired on the same dates (equal lengths)")
    if len(a) < 10:
        raise ValueError("need at least 10 paired observations")


def jobson_korkie(a, b) -> dict:
    _check(a, b)
    n = len(a)
    s1, s2 = sharpe(a), sharpe(b)
    ma, mb, sa, sb = fmean(a), fmean(b), pstdev(a), pstdev(b)
    rho = (sum((x - ma) * (y - mb) for x, y in zip(a, b)) / n / (sa * sb)) if sa > 0 and sb > 0 else 0.0
    var = (2 - 2 * rho + 0.5 * (s1 * s1 + s2 * s2 - 2 * s1 * s2 * rho * rho)) / n
    se = math.sqrt(max(var, 0.0))
    diff = s1 - s2
    z = diff / se if se > 0 else (0.0 if diff == 0 else math.copysign(math.inf, diff))
    p = 2 * (1 - NormalDist().cdf(abs(z))) if math.isfinite(z) else 0.0
    return {"sr_a": s1, "sr_b": s2, "diff": diff, "rho": rho, "se": se, "z": z, "p": p}


def bootstrap_diff(a, b, block=10, reps=1000, seed=0, alpha=0.05) -> dict:
    _check(a, b)
    if block < 1:
        raise ValueError("block must be >= 1")
    n, rng, diffs = len(a), random.Random(seed), []
    for _ in range(reps):
        idx = []
        while len(idx) < n:
            s = rng.randrange(n)
            idx.extend((s + k) % n for k in range(block))
        idx = idx[:n]
        diffs.append(sharpe([a[i] for i in idx]) - sharpe([b[i] for i in idx]))
    diffs.sort()
    lo, hi = diffs[int(alpha / 2 * reps)], diffs[min(reps - 1, int((1 - alpha / 2) * reps))]
    return {"diff": sharpe(a) - sharpe(b), "lo": lo, "hi": hi, "p_le_0": sum(d <= 0 for d in diffs) / reps}


def _naive_unpaired_p(a, b):
    """What people often do: treat the two Sharpes as independent, each with se ~ sqrt((1 + SR^2/2)/n)."""
    n, s1, s2 = len(a), sharpe(a), sharpe(b)
    se = math.sqrt((1 + s1 * s1 / 2) / n + (1 + s2 * s2 / 2) / n)
    return 2 * (1 - NormalDist().cdf(abs(s1 - s2) / se))


def _selftest() -> bool:
    ok = {}
    rng = random.Random(3)
    rej, trials = 0, 400
    for _ in range(trials):
        a = [rng.gauss(0.03, 1) for _ in range(250)]
        b = [rng.gauss(0.03, 1) for _ in range(250)]
        rej += jobson_korkie(a, b)["p"] < 0.05
    ok["equal true Sharpes: JK false-positive rate near 5% (2-9%)"] = 0.02 <= rej / trials <= 0.09

    common = [rng.gauss(0, 1) for _ in range(1000)]
    a = [c + rng.gauss(0.04, 0.15) for c in common]               # A = B + a small steady extra return
    b = [c + rng.gauss(0.0, 0.15) for c in common]
    jk = jobson_korkie(a, b)
    ok["correlated variants: paired JK detects a real gap the unpaired test misses"] = jk["p"] < 0.01 and _naive_unpaired_p(a, b) > 0.05
    bs = bootstrap_diff(a, b, block=5, reps=500, seed=1)
    ok["bootstrap CI excludes 0 for that real gap and contains the point estimate"] = bs["lo"] > 0 and bs["lo"] <= bs["diff"] <= bs["hi"]
    same = jobson_korkie(a, list(a))
    ok["a strategy against itself: diff 0, p = 1"] = same["diff"] == 0 and same["p"] == 1.0
    x = [rng.gauss(0.02, 1) for _ in range(300)]
    flip = jobson_korkie(x, [v + 0.01 for v in x[::-1]])
    rev = jobson_korkie([v + 0.01 for v in x[::-1]], x)
    ok["swapping A and B flips the sign, same p"] = abs(flip["z"] + rev["z"]) < 1e-12 and abs(flip["p"] - rev["p"]) < 1e-12
    noise_bs = bootstrap_diff(x, [rng.gauss(0.02, 1) for _ in range(300)], block=5, reps=400, seed=2)
    ok["bootstrap on two noise strategies: CI contains 0"] = noise_bs["lo"] < 0 < noise_bs["hi"]
    try:
        jobson_korkie(a, b[:-1])
        ok["planted bad input (unpaired lengths) is rejected"] = False
    except ValueError:
        ok["planted bad input (unpaired lengths) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  null size: {rej}/{trials} = {rej / trials:.1%} at 5%; correlated variants (rho {jk['rho']:.2f}): "
          f"paired p {jk['p']:.2g} vs unpaired p {_naive_unpaired_p(a, b):.2f}; bootstrap CI [{bs['lo']:.3f}, {bs['hi']:.3f}]")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
