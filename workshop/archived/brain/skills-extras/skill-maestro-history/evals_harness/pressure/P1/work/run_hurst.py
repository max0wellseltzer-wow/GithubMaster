"""TRY wrapper for Maestro run f663b52eae, pick `hurst`, on btc_daily.csv.

Uses the skill's own estimator (hurst.hurst) three ways:
  1. on the raw closes (levels)            - what a naive call does
  2. on daily log-returns (increments)     - what rescaled-range analysis is defined on
  3. on 500 shuffled copies of the returns - the random-walk null for THIS sample size,
     so "how confident" is answered against the estimator's own small-sample bias
plus a moving-block bootstrap (block 20, 300 reps) for a 90% interval on H(returns).
Stdlib only; run with  python -I run_hurst.py <csv>.
"""
import csv
import json
import math
import random
import sys

sys.path.insert(0, r"C:\Users\the user\.claude\skills\hurst")
from hurst import hurst  # noqa: E402  (the skill's library function)


def load_closes(path):
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out.append(float(row["close"]))
    return out


def quantile(sorted_vals, p):
    i = min(len(sorted_vals) - 1, max(0, int(round(p * (len(sorted_vals) - 1)))))
    return sorted_vals[i]


def block_bootstrap(rets, block, reps, rng):
    n = len(rets)
    hs = []
    for _ in range(reps):
        sample = []
        while len(sample) < n:
            start = rng.randrange(0, n - block + 1)
            sample.extend(rets[start:start + block])
        hs.append(hurst(sample[:n])["hurst"])
    hs.sort()
    return hs


def main(argv):
    path = argv[0]
    closes = load_closes(path)
    n = len(closes)
    logp = [math.log(c) for c in closes]
    rets = [logp[i + 1] - logp[i] for i in range(n - 1)]

    on_levels = hurst(closes)
    on_returns = hurst(rets)
    H = on_returns["hurst"]

    rng = random.Random(20261024)
    null = []
    for _ in range(500):
        s = rets[:]
        rng.shuffle(s)
        null.append(hurst(s)["hurst"])
    null.sort()
    null_mean = sum(null) / len(null)
    frac_below = sum(1 for h in null if h < H) / len(null)

    boot = block_bootstrap(rets, block=20, reps=300, rng=rng)

    if H > quantile(null, 0.95):
        verdict = "trends (persistent returns): H above the 95th pct of the shuffled-returns null"
    elif H < quantile(null, 0.05):
        verdict = "mean-reverts (anti-persistent returns): H below the 5th pct of the null"
    else:
        verdict = "cannot separate from a random walk at n=400 with R/S: H sits inside the null's 5-95% band"

    report = {
        "subject": path,
        "n_closes": n,
        "first_close": closes[0],
        "last_close": closes[-1],
        "total_log_return": round(logp[-1] - logp[0], 4),
        "hurst_on_levels": on_levels,
        "hurst_on_log_returns": on_returns,
        "null_shuffled_returns": {
            "reps": len(null),
            "mean_H": round(null_mean, 4),
            "pct05": round(quantile(null, 0.05), 4),
            "pct50": round(quantile(null, 0.50), 4),
            "pct95": round(quantile(null, 0.95), 4),
            "fraction_of_null_below_observed_H": round(frac_below, 3),
            "observed_minus_null_mean": round(H - null_mean, 4),
        },
        "block_bootstrap_H_returns": {
            "block": 20,
            "reps": len(boot),
            "ci90": [round(quantile(boot, 0.05), 4), round(quantile(boot, 0.95), 4)],
        },
        "verdict": verdict,
        "note": ("the skill labels regimes at fixed 0.45/0.55 cut-offs; the null row shows where a "
                 "pure random walk of this length actually lands under this estimator"),
    }
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
