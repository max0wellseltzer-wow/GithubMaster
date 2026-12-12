"""precision.py: the precision of stale_law.py's sampled hits, from a reader's labels. Prints FINDING / NOISE / NOT-HERE counts, the
share of FINDING among judged rows with an exact Clopper-Pearson 95% interval, the same by reach, and the kill-rule verdict
(fewer than 5 FINDING in 20 judged rows kills that version). usage: python -I precision.py sample_v1.jsonl sample_labels_v1.jsonl [v2 ...]"""
import json
import math
import sys
from collections import Counter


def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def clopper(k, n, alpha=0.05):
    if n == 0:
        return float("nan"), float("nan")
    def bis(f, lo=0.0, hi=1.0):
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if f(mid) else (mid, hi)
        return (lo + hi) / 2
    lo = 0.0 if k == 0 else bis(lambda p: 1 - binom_cdf(k - 1, n, p) >= alpha / 2)
    hi = 1.0 if k == n else bis(lambda p: binom_cdf(k, n, p) <= alpha / 2)
    return lo, hi


def main(pairs):
    for sample_path, labels_path in zip(pairs[::2], pairs[1::2]):
        sample = {r["n"]: r for r in (json.loads(l) for l in open(sample_path, encoding="utf8") if l.strip())}
        labels = [json.loads(l) for l in open(labels_path, encoding="utf8") if l.strip()]
        c = Counter(x["verdict"] for x in labels)
        judged = [x for x in labels if x["verdict"] in ("FINDING", "NOISE")]
        k, n = sum(1 for x in judged if x["verdict"] == "FINDING"), len(judged)
        lo, hi = clopper(k, n)
        print(f"{labels_path}: {dict(c)}; precision {k}/{n} = {k / n if n else float('nan'):.2f} [95% CI {lo:.2f}, {hi:.2f}]; "
              f"kill rule (<5 FINDING in 20): {'KILLED' if k < 5 else 'survives'}")
        by = Counter((x.get("reach") or sample.get(x["n"], {}).get("reach") or "?", x["verdict"]) for x in labels)
        reaches = sorted({r for r, _ in by})
        for r in reaches:
            f, nn = by[(r, "FINDING")], by[(r, "FINDING")] + by[(r, "NOISE")]
            print(f"   {r:11} FINDING {f}/{nn}")


if __name__ == "__main__":
    main(sys.argv[1:])
