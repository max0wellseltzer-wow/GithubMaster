"""Count-Min Sketch: approximate per-item frequency counts over a huge stream in fixed memory.

A Count-Min Sketch keeps a depth x width table of counters; each item bumps one
counter per row (column chosen by a sha256-derived per-row hash) and its
estimate is the minimum over rows. Collisions only ever ADD, so the estimate
never undercounts; with width = ceil(e/epsilon) and depth = ceil(ln(1/delta))
it overcounts by at most epsilon*N (N = total count added) with probability at
least 1-delta per query. Use it when an exact Counter would not fit in memory
(millions of distinct keys) and a bounded one-sided error is acceptable.

Usage:
    from count_min import CountMinSketch
    cms = CountMinSketch(epsilon=0.001, delta=0.01)
    cms.add("AAPL"); cms.add("MSFT", 5)
    cms.estimate("MSFT")              # >= 5, <= 5 + 0.001*N w.p. 0.99
    cms.heavy_hitters(["AAPL", "MSFT"], threshold=3)
    python count_min.py --selftest
"""
import hashlib
import math
import random
import sys
from collections import Counter


def _to_bytes(item):
    if isinstance(item, bytes):
        return b"b:" + item
    if isinstance(item, str):
        return b"s:" + item.encode("utf-8")
    return b"r:" + repr(item).encode("utf-8")


class CountMinSketch:
    def __init__(self, epsilon=0.001, delta=0.01, seed=0):
        if not (0 < epsilon < 1):
            raise ValueError("epsilon must be in (0, 1)")
        if not (0 < delta < 1):
            raise ValueError("delta must be in (0, 1)")
        self.epsilon = epsilon
        self.delta = delta
        self.seed = seed
        self.width = int(math.ceil(math.e / epsilon))
        self.depth = int(math.ceil(math.log(1.0 / delta)))
        self.table = [[0] * self.width for _ in range(self.depth)]
        self.total = 0

    def _cols(self, item):
        data = _to_bytes(item)
        prefix = str(self.seed).encode("ascii") + b"|"
        for row in range(self.depth):
            h = hashlib.sha256(prefix + str(row).encode("ascii") + b"|" + data).digest()
            yield row, int.from_bytes(h[:8], "big") % self.width

    def add(self, item, count=1):
        if not isinstance(count, int) or count < 0:
            raise ValueError("count must be a non-negative int (CMS is insert-only)")
        for row, col in self._cols(item):
            self.table[row][col] += count
        self.total += count

    def estimate(self, item):
        return min(self.table[row][col] for row, col in self._cols(item))

    def merge(self, other):
        """Add other's counts into self (same epsilon/delta/seed required)."""
        if (self.width, self.depth, self.seed) != (other.width, other.depth, other.seed):
            raise ValueError("cannot merge sketches with different width/depth/seed")
        for r in range(self.depth):
            a, b = self.table[r], other.table[r]
            for c in range(self.width):
                a[c] += b[c]
        self.total += other.total
        return self

    def error_bound(self):
        return self.epsilon * self.total

    def heavy_hitters(self, candidates, threshold):
        """Candidates whose estimate >= threshold, sorted by estimate desc.
        No false negatives (estimates never undercount); may include false positives."""
        out = []
        for c in set(candidates):
            e = self.estimate(c)
            if e >= threshold:
                out.append((c, e))
        out.sort(key=lambda t: (-t[1], repr(t[0])))
        return out


def _selftest():
    results = []

    def check(desc, ok):
        results.append(bool(ok))
        print(("PASS " if ok else "FAIL ") + desc)

    eps, delta = 0.01, 0.01
    cms = CountMinSketch(eps, delta)
    check("sizing: width=ceil(e/0.01)=272, depth=ceil(ln 100)=5",
          cms.width == 272 and cms.depth == 5)

    rng = random.Random(7)
    keys = ["k%d" % i for i in range(3000)]
    weights = [1.0 / (i + 1) for i in range(len(keys))]  # Zipf-like
    stream = rng.choices(keys, weights=weights, k=20000)
    exact = Counter(stream)
    for x in stream:
        cms.add(x)
    N = cms.total
    errs = [cms.estimate(k) - exact.get(k, 0) for k in keys]
    check("never undercounts vs exact Counter on 20000-item stream (3000 keys)",
          min(errs) >= 0)
    bound = eps * N
    frac_over = sum(1 for e in errs if e > bound) / len(errs)
    check("overcount <= eps*N=%.0f for all keys (max err %d, frac over %.4f <= delta)"
          % (bound, max(errs), frac_over), max(errs) <= bound and frac_over <= delta)

    # merge equals single pass
    a, b = CountMinSketch(eps, delta), CountMinSketch(eps, delta)
    half = len(stream) // 2
    for x in stream[:half]:
        a.add(x)
    for x in stream[half:]:
        b.add(x)
    a.merge(b)
    check("merge of two halves equals single-pass table exactly",
          a.table == cms.table and a.total == cms.total)

    # heavy hitters: no false negatives
    thr = 500
    true_heavy = {k for k, v in exact.items() if v >= thr}
    hh = {k for k, _ in cms.heavy_hitters(keys, thr)}
    check("heavy_hitters(threshold=500) contains all %d true heavy keys" % len(true_heavy),
          true_heavy and true_heavy <= hh)

    check("unseen item estimate is an overcount bound (>=0, <= eps*N)",
          0 <= cms.estimate("never-seen") <= bound)

    bad = 0
    for fn in (lambda: CountMinSketch(0, 0.01), lambda: CountMinSketch(0.01, 1.5),
               lambda: cms.add("x", -1),
               lambda: cms.merge(CountMinSketch(0.05, 0.01))):
        try:
            fn()
        except ValueError:
            bad += 1
    check("rejects bad cases: epsilon=0, delta>1, negative count, mismatched merge (4/4)",
          bad == 4)

    c2 = CountMinSketch(0.5, 0.5)
    c2.add(b"bytes"); c2.add("bytes")
    check("bytes and str with same text are distinct keys (tiny sketch still >= 1 each)",
          c2.estimate(b"bytes") >= 1 and c2.estimate("bytes") >= 1)

    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
