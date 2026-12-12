"""Welford running statistics: exact one-pass count/mean/variance/stdev/min/max, mergeable, plus EWMA.

The textbook shortcut var = E[x^2] - E[x]^2 subtracts two huge, nearly equal
numbers and loses every significant digit when values sit on a large offset
(prices near 1e9, epoch timestamps). Welford's update keeps a running mean and
a running sum of squared deviations M2, so it stays accurate in one pass with
O(1) memory. Two accumulators (e.g. per-file or per-worker) combine exactly
with Chan's parallel formula, so merge() equals a single pass over all data.
The Ewma class gives an exponentially weighted mean/variance with decay alpha
for drifting streams where recent values should count more.

Usage:
    from welford import Welford, Ewma
    w = Welford(); w.update_many([1e9 + 4, 1e9 + 7, 1e9 + 13, 1e9 + 16])
    w.mean, w.variance, w.sample_variance, w.stdev, w.min, w.max
    w.merge(other_welford)
    e = Ewma(alpha=0.1); e.update(x); e.mean, e.variance
    python welford.py --selftest
"""
import math
import random
import statistics
import sys


def _check_value(x):
    x = float(x)
    if not math.isfinite(x):
        raise ValueError("non-finite value %r would poison the accumulator" % x)
    return x


class Welford:
    def __init__(self):
        self.n = 0
        self.mean = 0.0
        self.m2 = 0.0
        self.min = math.inf
        self.max = -math.inf

    def update(self, x):
        x = _check_value(x)
        self.n += 1
        d = x - self.mean
        self.mean += d / self.n
        self.m2 += d * (x - self.mean)
        if x < self.min:
            self.min = x
        if x > self.max:
            self.max = x

    def update_many(self, xs):
        for x in xs:
            self.update(x)
        return self

    @property
    def variance(self):
        """Population variance (divide by n)."""
        if self.n < 1:
            raise ValueError("variance of empty accumulator")
        return self.m2 / self.n

    @property
    def sample_variance(self):
        """Sample variance (divide by n-1)."""
        if self.n < 2:
            raise ValueError("sample variance needs n >= 2")
        return self.m2 / (self.n - 1)

    @property
    def stdev(self):
        return math.sqrt(self.variance)

    @property
    def sample_stdev(self):
        return math.sqrt(self.sample_variance)

    def merge(self, other):
        """Combine other into self (Chan et al. parallel formula). Returns self."""
        if other.n == 0:
            return self
        if self.n == 0:
            self.n, self.mean, self.m2 = other.n, other.mean, other.m2
            self.min, self.max = other.min, other.max
            return self
        n = self.n + other.n
        d = other.mean - self.mean
        self.mean += d * other.n / n
        self.m2 += other.m2 + d * d * self.n * other.n / n
        self.n = n
        self.min = min(self.min, other.min)
        self.max = max(self.max, other.max)
        return self


class Ewma:
    """Exponentially weighted mean/variance (Finch 2009 incremental form).
    alpha in (0, 1]: weight of the newest value; first value initialises the mean."""

    def __init__(self, alpha):
        if not (0 < alpha <= 1):
            raise ValueError("alpha must be in (0, 1]")
        self.alpha = alpha
        self.n = 0
        self.mean = 0.0
        self.variance = 0.0

    def update(self, x):
        x = _check_value(x)
        self.n += 1
        if self.n == 1:
            self.mean, self.variance = x, 0.0
            return
        d = x - self.mean
        incr = self.alpha * d
        self.mean += incr
        self.variance = (1 - self.alpha) * (self.variance + d * incr)

    @property
    def stdev(self):
        return math.sqrt(self.variance)


def _naive_pvariance(xs):
    n = len(xs)
    s = sum(xs)
    ss = sum(x * x for x in xs)
    return ss / n - (s / n) ** 2


def _selftest():
    results = []

    def check(desc, ok):
        results.append(bool(ok))
        print(("PASS " if ok else "FAIL ") + desc)

    rng = random.Random(5)
    xs = [rng.gauss(3.0, 2.0) for _ in range(2000)]
    w = Welford().update_many(xs)
    rel = lambda a, b: abs(a - b) <= 1e-9 * max(1.0, abs(b))
    check("mean/pvariance/variance match statistics module on 2000 gaussians",
          rel(w.mean, statistics.mean(xs)) and rel(w.variance, statistics.pvariance(xs))
          and rel(w.sample_variance, statistics.variance(xs)))
    check("min/max match builtins", w.min == min(xs) and w.max == max(xs))

    big = [1e9 + v for v in (4, 7, 13, 16)]
    wb = Welford().update_many(big)
    naive = _naive_pvariance(big)
    check("1e9 offset: welford pvariance %.6f == 22.5, naive formula gives %.1f (visibly wrong)"
          % (wb.variance, naive), abs(wb.variance - 22.5) < 1e-6 and abs(naive - 22.5) > 1.0)

    offs = [1e9 + x for x in xs[:500]]
    wo = Welford().update_many(offs)
    check("1e9 offset on 500 gaussians: welford variance matches unshifted exact to 1e-6 rel",
          abs(wo.variance - statistics.pvariance(xs[:500])) <= 1e-6 * statistics.pvariance(xs[:500]))

    parts = [xs[:3], xs[3:700], xs[700:]]
    acc = Welford()
    for p in parts:
        acc.merge(Welford().update_many(p))
    acc.merge(Welford())  # empty merge is a no-op
    check("merge of 3 chunks (+empty) equals single pass (n, mean, var, min, max)",
          acc.n == w.n and rel(acc.mean, w.mean) and rel(acc.variance, w.variance)
          and acc.min == w.min and acc.max == w.max)

    alpha = 0.2
    seq = [rng.uniform(-5, 5) for _ in range(60)]
    e = Ewma(alpha)
    for v in seq:
        e.update(v)
    n = len(seq)
    wts = [(1 - alpha) ** (n - 1)] + [alpha * (1 - alpha) ** (n - 1 - i) for i in range(1, n)]
    ref_mean = sum(wi * xi for wi, xi in zip(wts, seq))
    ref_var = sum(wi * (xi - ref_mean) ** 2 for wi, xi in zip(wts, seq))
    check("EWMA(alpha=0.2) mean/variance equal brute-force exponentially weighted reference "
          "(mean %.4f, var %.4f)" % (ref_mean, ref_var),
          abs(e.mean - ref_mean) < 1e-9 and abs(e.variance - ref_var) < 1e-9)

    e1 = Ewma(1.0)
    for v in (3, 9, 4):
        e1.update(v)
    ec = Ewma(0.3)
    for _ in range(10):
        ec.update(1e9 + 0.5)
    check("EWMA alpha=1 tracks last value with var 0; constant 1e9 stream has var 0",
          e1.mean == 4 and e1.variance == 0 and ec.variance == 0 and ec.mean == 1e9 + 0.5)

    bad = 0
    for fn in (lambda: Welford().variance, lambda: Welford().update_many([1.0]).sample_variance,
               lambda: Welford().update(float("nan")), lambda: Ewma(0), lambda: Ewma(1.5)):
        try:
            fn()
        except ValueError:
            bad += 1
    check("rejects bad cases: empty variance, n=1 sample var, NaN input, alpha=0, alpha>1 (5/5)",
          bad == 5)

    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
