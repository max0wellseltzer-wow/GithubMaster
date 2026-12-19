#!/usr/bin/env python3
"""Small-sample stats, stdlib only (no scipy).
  saving_stats.py ci K N              exact Clopper-Pearson 95% interval for K hits in N
  saving_stats.py fisher A B C D      Fisher exact two-sided p for [[A,B],[C,D]] (A,B = arm 1 right/wrong)
  saving_stats.py paired FILE|-       CSV with header case,a,b (numbers per case): paired sign-flip permutation p
  saving_stats.py holm P1 P2 ...      Holm-adjusted p-values
"""
import csv
import itertools
import random
import sys
from math import comb


def _tail_ge(k, n, p):
    return sum(comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k, n + 1))


def _bisect(f, lo, hi):
    for _ in range(80):
        mid = (lo + hi) / 2
        if f(mid):
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def cp_interval(k, n, alpha=0.05):
    lo = 0.0 if k == 0 else _bisect(lambda p: _tail_ge(k, n, p) >= alpha / 2, 0.0, 1.0)
    hi = 1.0 if k == n else _bisect(lambda p: _tail_ge(k + 1, n, p) >= 1 - alpha / 2, 0.0, 1.0)
    return lo, hi


def fisher_p(a, b, c, d):
    r1, c1, n = a + b, a + c, a + b + c + d

    def pr(x):
        return comb(r1, x) * comb(n - r1, c1 - x) / comb(n, c1)

    obs = pr(a)
    return min(1.0, sum(pr(x) for x in range(max(0, c1 - (n - r1)), min(r1, c1) + 1) if pr(x) <= obs * (1 + 1e-9)))


def perm_p(a, b, n=20000, seed=7):
    diffs = [x - y for x, y in zip(a, b)]
    obs = abs(sum(diffs))
    m = len(diffs)
    if m <= 16:
        hits = sum(abs(sum(s * d for s, d in zip(signs, diffs))) >= obs - 1e-12
                   for signs in itertools.product((1, -1), repeat=m))
        return hits / 2**m
    rng = random.Random(seed)
    hits = sum(abs(sum(d if rng.random() < 0.5 else -d for d in diffs)) >= obs - 1e-12 for _ in range(n))
    return (hits + 1) / (n + 1)


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, run = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = run
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, rest = argv[1], argv[2:]
    if cmd == "ci":
        k, n = int(rest[0]), int(rest[1])
        lo, hi = cp_interval(k, n)
        print(f"{k}/{n} exact 95% interval {lo*100:.1f}% to {hi*100:.1f}%")
    elif cmd == "fisher":
        print("Fisher exact two-sided p = %.4f" % fisher_p(*map(int, rest[:4])))
    elif cmd == "paired":
        fh = sys.stdin if rest[0] == "-" else open(rest[0], newline="")
        rows = list(csv.DictReader(fh))
        a, b = [float(r["a"]) for r in rows], [float(r["b"]) for r in rows]
        dec = sum(1 for x, y in zip(a, b) if x != y)
        note = "  TOO FEW decisive cases (<6): no verdict" if dec < 6 else ""
        print(f"cases {len(rows)}, decisive {dec}, mean diff {sum(a)/len(a)-sum(b)/len(b):+.3f}, "
              f"sign-flip p = {perm_p(a, b):.4f}{note}")
    elif cmd == "holm":
        ps = [float(x) for x in rest]
        print(" ".join("%.4f" % q for q in holm(ps)))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
