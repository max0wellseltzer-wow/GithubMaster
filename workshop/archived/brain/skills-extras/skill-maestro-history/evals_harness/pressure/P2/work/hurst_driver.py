"""Driver for the hurst skill (C:\\Users\\the user\\.claude\\skills\\hurst\\hurst.py) on a date,close CSV.

Runs hurst() on the log returns (the series the skill's doc says to feed; log PRICE is integrated and always
reads as trending), on log price for the record, on each half for stability, and on seeded shuffles of the
returns: a shuffle keeps every return but destroys their order, so the shuffle H distribution is the
no-memory null for THIS sample size and distribution (the R/S estimator is biased above 0.5 at finite n).
Confidence is read from where the real H sits in that null.

    python -I hurst_driver.py prices.csv [--shuffles 2000] [--seed 7]
"""
import csv
import math
import random
import sys

sys.path.insert(0, r"C:\Users\the user\.claude\skills\hurst")
from hurst import hurst  # noqa: E402


def load_closes(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                rows.append((r["date"], float(r["close"])))
            except (KeyError, ValueError):
                continue
    return rows


def pct_rank(value, sample):
    below = sum(1 for s in sample if s < value)
    return 100.0 * below / len(sample)


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    path = argv[0]
    shuffles = int(argv[argv.index("--shuffles") + 1]) if "--shuffles" in argv else 2000
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 7
    rows = load_closes(path)
    closes = [c for _, c in rows]
    if len(closes) < 130:
        print(f"too short: {len(closes)} closes")
        return 1
    logp = [math.log(c) for c in closes]
    rets = [b - a for a, b in zip(logp, logp[1:])]
    print(f"subject {path}")
    print(f"rows {len(rows)}  {rows[0][0]} -> {rows[-1][0]}  close {closes[0]} -> {closes[-1]}  "
          f"total log change {logp[-1] - logp[0]:+.4f}")

    real = hurst(rets)
    print(f"hurst(log returns): H={real['hurst']} n={real['n']} regime='{real['regime']}'")
    price = hurst(logp)
    print(f"hurst(log price):   H={price['hurst']} n={price['n']} regime='{price['regime']}'  "
          "(integrated series: reads as trending by construction, per the skill's doc; not the verdict)")
    half = len(rets) // 2
    h1, h2 = hurst(rets[:half]), hurst(rets[half:])
    print(f"halves (stability): first H={h1['hurst']} '{h1['regime']}'  second H={h2['hurst']} '{h2['regime']}'")

    rng = random.Random(seed)
    null = []
    work = list(rets)
    for _ in range(shuffles):
        rng.shuffle(work)
        null.append(hurst(work)["hurst"])
    null.sort()
    mean = sum(null) / len(null)
    sd = (sum((v - mean) ** 2 for v in null) / (len(null) - 1)) ** 0.5
    q = lambda p: null[min(len(null) - 1, int(p * len(null)))]
    rank = pct_rank(real["hurst"], null)
    two_sided = 2 * min(rank, 100 - rank) / 100
    print(f"shuffle null ({shuffles} shuffles, seed {seed}; order destroyed, returns kept): "
          f"mean H={mean:.4f} sd={sd:.4f}  2.5%={q(0.025):.4f} 50%={q(0.5):.4f} 97.5%={q(0.975):.4f}")
    print(f"real H sits at the {rank:.1f}th percentile of the null; two-sided p={two_sided:.3f}; "
          f"distance from null mean = {(real['hurst'] - mean) / sd:+.2f} sd")
    if two_sided <= 0.05:
        label = "TRENDS (persistent)" if real["hurst"] > mean else "MEAN-REVERTS (anti-persistent)"
        conf = "the memory is unlikely to be chance (p <= 0.05 against shuffled returns)"
    elif two_sided <= 0.20:
        label = ("leans trending" if real["hurst"] > mean else "leans mean-reverting")
        conf = "weak: within what shuffled returns produce about one time in five or less"
    else:
        label = "indistinguishable from a random walk"
        conf = "no confidence either way: shuffled (memoryless) returns give this H routinely"
    print(f"VERDICT: {label}; confidence: {conf}")
    print("note: the skill's thresholds (0.45/0.55) are for long series; at n~400 the shuffle null is the fair "
          "yardstick, which is why it is reported alongside the label")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
