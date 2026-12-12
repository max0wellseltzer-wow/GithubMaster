"""Driver for Maestro run 241dbe0f60: run the hurst skill's hurst() on a date,close CSV.

Usage: python -I run_hurst.py <csv> [n_shuffles]

- H on daily log-returns is the question's answer (H > 0.5 moves continue = trending; H < 0.5 moves
  reverse = mean-reverting; ~0.5 no memory). H on the close LEVELS is shown only for comparison: the
  skill's own selftest shows any integrated series scores high on levels, so levels alone cannot answer.
- Confidence: a shuffled-returns null. Shuffling keeps the exact return distribution (and drift) but
  destroys memory, so the spread of H on shuffles is the no-memory band for THIS sample size, including
  the small-sample bias of rescaled range. Where the observed H falls in that band is the confidence.
Scratch file; writes nothing.
"""
import csv
import math
import random
import sys

sys.path.insert(0, r"C:\Users\the user\.claude\skills\hurst")   # -I adds nothing to sys.path, so name it
from hurst import hurst  # noqa: E402


def main(argv):
    path = argv[0]
    k = int(argv[1]) if len(argv) > 1 else 500
    closes = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            closes.append(float(row["close"]))
    rets = [math.log(b / a) for a, b in zip(closes, closes[1:])]
    print(f"subject: {path}")
    print(f"rows: {len(closes)} closes, first {closes[0]} last {closes[-1]}, "
          f"total change {100 * (closes[-1] / closes[0] - 1):+.1f}%")

    lev = hurst(closes)
    ret = hurst(rets)
    print(f"hurst(levels):  H={lev['hurst']}  regime={lev['regime']}  n={lev['n']}  (comparison only)")
    print(f"hurst(returns): H={ret['hurst']}  regime={ret['regime']}  n={ret['n']}  (the answer)")

    rng = random.Random(20261024)
    null = []
    for _ in range(k):
        s = rets[:]
        rng.shuffle(s)
        null.append(hurst(s)["hurst"])
    null.sort()
    h = ret["hurst"]
    ge = sum(1 for v in null if v >= h)
    le = sum(1 for v in null if v <= h)
    p_two = min(1.0, 2 * min(ge, le) / k)
    lo, hi = null[int(0.025 * k)], null[int(0.975 * k) - 1]
    mean_null = sum(null) / k
    sd_null = (sum((v - mean_null) ** 2 for v in null) / (k - 1)) ** 0.5
    z = (h - mean_null) / sd_null if sd_null else float("nan")
    print(f"null (returns shuffled x{k}, memory destroyed): mean H={mean_null:.4f}  sd={sd_null:.4f}  "
          f"95% band [{lo:.4f}, {hi:.4f}]")
    print(f"observed H vs null: z={z:+.2f}  two-sided permutation p={p_two:.3f}  "
          f"(shuffles >= observed: {ge}/{k}; <= observed: {le}/{k})")
    if h > hi:
        call = "returns are MORE persistent than no-memory: evidence of TRENDING"
    elif h < lo:
        call = "returns are LESS persistent than no-memory: evidence of MEAN REVERSION"
    else:
        call = "inside the no-memory band: NOT distinguishable from a random walk at this sample size"
    print(f"call: {call}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
