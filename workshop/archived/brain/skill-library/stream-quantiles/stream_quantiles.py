"""Running quantiles over a stream without storing the stream.

Two estimators, both fixed-memory and pure stdlib. P2Quantile is the P-squared
algorithm of Jain & Chlamtac (1985): it tracks ONE quantile q with exactly five
markers whose heights are nudged by piecewise-parabolic interpolation as each
value arrives, so memory is O(1) no matter how long the stream is. StreamHistogram
is a mergeable bounded summary (Ben-Haim & Tom-Tov streaming histogram): at most
`max_bins` (centroid, count) pairs, the two closest centroids merged whenever the
budget is exceeded; it answers ANY quantile at once and two summaries built on
different shards can be merged. Both report how many numbers they keep, so you
can see the memory you paid versus the n you saw. Why: median / p90 / p99 of a
latency, slippage or PnL stream that is too long (or too live) to sort.

Usage:
    from stream_quantiles import P2Quantile, StreamHistogram
    p = P2Quantile(0.99); [p.add(x) for x in xs]; p.value(), p.memory()
    h = StreamHistogram(100); h.extend(xs); h.quantile(0.5); h.merge(other)
    python stream_quantiles.py --q 0.5,0.9,0.99 < numbers.txt   # one number per line
    python stream_quantiles.py --selftest
"""
import bisect
import math
import random
import statistics
import sys


def _check_q(q):
    if not isinstance(q, (int, float)) or isinstance(q, bool) or not (0.0 <= q <= 1.0) or q != q:
        raise ValueError("quantile q must be a number in [0, 1], got %r" % (q,))
    return float(q)


def _check_x(x):
    x = float(x)
    if math.isnan(x) or math.isinf(x):
        raise ValueError("stream values must be finite, got %r" % (x,))
    return x


def _exact_quantile(sorted_xs, q):
    """Linear-interpolated quantile (same convention as numpy 'linear')."""
    n = len(sorted_xs)
    if n == 0:
        raise ValueError("quantile of an empty stream")
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    return sorted_xs[lo] + (pos - lo) * (sorted_xs[hi] - sorted_xs[lo])


class P2Quantile:
    """P-squared single-quantile estimator: 5 markers, O(1) memory and time per value."""

    def __init__(self, q):
        self.p = _check_q(q)
        self.n = 0
        self._init = []          # first five values
        self.h = None            # marker heights
        self.pos = None          # marker positions (1-based)
        self.want = None         # desired positions
        p = self.p
        self.dn = [0.0, p / 2.0, p, (1.0 + p) / 2.0, 1.0]

    def add(self, x):
        x = _check_x(x)
        self.n += 1
        if self.h is None:
            self._init.append(x)
            if len(self._init) == 5:
                self._init.sort()
                p = self.p
                self.h = list(self._init)
                self.pos = [1, 2, 3, 4, 5]
                self.want = [1.0, 1 + 2 * p, 1 + 4 * p, 3 + 2 * p, 5.0]
            return
        h, pos = self.h, self.pos
        if x < h[0]:
            h[0] = x
            k = 0
        elif x >= h[4]:
            h[4] = x
            k = 3
        else:
            k = bisect.bisect_right(h, x) - 1   # h[k] <= x < h[k+1]
            k = min(max(k, 0), 3)
        for i in range(k + 1, 5):
            pos[i] += 1
        for i in range(5):
            self.want[i] += self.dn[i]
        for i in (1, 2, 3):
            d = self.want[i] - pos[i]
            if (d >= 1 and pos[i + 1] - pos[i] > 1) or (d <= -1 and pos[i - 1] - pos[i] < -1):
                s = 1 if d > 0 else -1
                qp = self._parabolic(i, s)
                if not (h[i - 1] < qp < h[i + 1]):
                    qp = h[i] + s * (h[i + s] - h[i]) / (pos[i + s] - pos[i])
                h[i] = qp
                pos[i] += s

    def _parabolic(self, i, s):
        h, n = self.h, self.pos
        return h[i] + s / (n[i + 1] - n[i - 1]) * (
            (n[i] - n[i - 1] + s) * (h[i + 1] - h[i]) / (n[i + 1] - n[i])
            + (n[i + 1] - n[i] - s) * (h[i] - h[i - 1]) / (n[i] - n[i - 1]))

    def extend(self, xs):
        for x in xs:
            self.add(x)
        return self

    def value(self):
        if self.n == 0:
            raise ValueError("quantile of an empty stream")
        if self.h is None:                       # fewer than 5 values: exact
            return _exact_quantile(sorted(self._init), self.p)
        return self.h[2]

    def memory(self):
        """Numbers held (heights + positions + desired positions)."""
        return len(self._init) if self.h is None else 15


class StreamHistogram:
    """Mergeable bounded quantile summary: <= max_bins (centroid, count) pairs."""

    def __init__(self, max_bins=100):
        if not isinstance(max_bins, int) or max_bins < 2:
            raise ValueError("max_bins must be an int >= 2")
        self.max_bins = max_bins
        self.bins = []           # sorted list of [centroid, count]
        self._buf = []
        self.n = 0
        self.lo = math.inf
        self.hi = -math.inf

    def add(self, x):
        x = _check_x(x)
        self.n += 1
        if x < self.lo:
            self.lo = x
        if x > self.hi:
            self.hi = x
        self._buf.append(x)
        if len(self._buf) >= self.max_bins:
            self._flush()
        return self

    def extend(self, xs):
        for x in xs:
            self.add(x)
        return self

    def _flush(self):
        if self._buf:
            self._absorb([[x, 1] for x in self._buf])
            self._buf = []

    def _absorb(self, new_bins):
        merged = sorted(self.bins + new_bins, key=lambda b: b[0])
        out = []
        for c, k in merged:                       # fold exact duplicates
            if out and out[-1][0] == c:
                out[-1][1] += k
            else:
                out.append([c, k])
        while len(out) > self.max_bins:           # merge closest adjacent pair
            best, bi = math.inf, 0
            for i in range(len(out) - 1):
                g = out[i + 1][0] - out[i][0]
                if g < best:
                    best, bi = g, i
            (c1, k1), (c2, k2) = out[bi], out[bi + 1]
            out[bi:bi + 2] = [[(c1 * k1 + c2 * k2) / (k1 + k2), k1 + k2]]
        self.bins = out

    def merge(self, other):
        """Fold another StreamHistogram into this one (in place); returns self."""
        if not isinstance(other, StreamHistogram):
            raise TypeError("can only merge another StreamHistogram")
        self._flush()
        other._flush()
        self.n += other.n
        self.lo = min(self.lo, other.lo)
        self.hi = max(self.hi, other.hi)
        self._absorb([list(b) for b in other.bins])
        return self

    def quantile(self, q):
        q = _check_q(q)
        if self.n == 0:
            raise ValueError("quantile of an empty stream")
        self._flush()
        bins = self.bins
        target = q * self.n
        # anchor points: (cumulative rank at centroid centre, centroid)
        pts = [(0.0, self.lo)]
        cum = 0.0
        for c, k in bins:
            pts.append((cum + k / 2.0, c))
            cum += k
        pts.append((float(self.n), self.hi))
        for j in range(1, len(pts)):
            r1, v1 = pts[j]
            if target <= r1:
                r0, v0 = pts[j - 1]
                if r1 == r0:
                    return v1
                return v0 + (target - r0) / (r1 - r0) * (v1 - v0)
        return self.hi

    def quantiles(self, qs):
        return {q: self.quantile(q) for q in qs}

    def memory(self):
        """Numbers held right now (2 per bin + buffered raw values + lo/hi)."""
        return 2 * len(self.bins) + len(self._buf) + 2


# ----------------------------------------------------------------- selftest
def _selftest():
    results = []

    def check(desc, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + desc)

    rng = random.Random(7)
    xs = [rng.gauss(0.0, 1.0) for _ in range(20000)]
    sx = sorted(xs)

    p50 = P2Quantile(0.5).extend(xs)
    err = abs(p50.value() - statistics.median(xs))
    check("P2 median vs statistics.median on 20000 N(0,1): |err|=%.4f < 0.03, memory=%d numbers"
          % (err, p50.memory()), err < 0.03 and p50.memory() == 15)

    p99 = P2Quantile(0.99).extend(xs)
    ex99 = _exact_quantile(sx, 0.99)
    err99 = abs(p99.value() - ex99)
    check("P2 p99 vs exact p99=%.3f: |err|=%.4f < 0.08" % (ex99, err99), err99 < 0.08)

    ys = [rng.expovariate(1.0) for _ in range(20000)]   # skewed stream
    p90 = P2Quantile(0.9).extend(ys)
    ex90 = _exact_quantile(sorted(ys), 0.9)
    check("P2 p90 on skewed Exp(1) stream vs exact %.3f: |err|=%.4f < 0.06"
          % (ex90, abs(p90.value() - ex90)), abs(p90.value() - ex90) < 0.06)

    small = P2Quantile(0.5).extend([5, 1, 3])
    check("P2 with <5 values is exact (median of 5,1,3 = 3)", small.value() == 3.0)

    h = StreamHistogram(100).extend(xs[:10000])
    ref = sorted(xs[:10000])
    errs = {q: abs(h.quantile(q) - _exact_quantile(ref, q)) for q in (0.5, 0.9, 0.99)}
    check("StreamHistogram(100) p50/p90/p99 within 0.03/0.04/0.10 of exact on 10000 values; "
          "memory=%d numbers" % h.memory(),
          errs[0.5] < 0.03 and errs[0.9] < 0.04 and errs[0.99] < 0.10 and len(h.bins) <= 100)

    a = StreamHistogram(100).extend(xs[:5000])
    b = StreamHistogram(100).extend(ys[:5000])          # different distribution shard
    a.merge(b)
    both = sorted(xs[:5000] + ys[:5000])
    merr = max(abs(a.quantile(q) - _exact_quantile(both, q)) for q in (0.25, 0.5, 0.75, 0.9))
    check("merged histogram of two shards matches exact quantiles of the union: max|err|=%.4f < 0.05, "
          "n=%d" % (merr, a.n), merr < 0.05 and a.n == 10000 and len(a.bins) <= 100)

    exact_small = StreamHistogram(50).extend([1, 2, 3, 4, 5])
    check("StreamHistogram min/max are exact (q=0 -> 1, q=1 -> 5)",
          exact_small.quantile(0.0) == 1.0 and exact_small.quantile(1.0) == 5.0)

    rejected = 0
    for bad in (lambda: P2Quantile(1.5), lambda: P2Quantile(0.5).add(float("nan")),
                lambda: P2Quantile(0.5).value(), lambda: StreamHistogram(10).quantile(-0.1),
                lambda: StreamHistogram(1), lambda: StreamHistogram(10).add(float("inf"))):
        try:
            bad()
        except ValueError:
            rejected += 1
    check("rejects bad input: q=1.5, NaN, empty stream, q=-0.1, max_bins=1, inf (%d/6 raised)"
          % rejected, rejected == 6)

    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        ok = _selftest()
        print("selftest %s" % ("OK" if ok else "FAILED"))
        return 0 if ok else 1
    if argv[0] == "--q" and len(argv) >= 2:
        qs = [float(s) for s in argv[1].split(",")]
        h = StreamHistogram(200)
        p2 = [P2Quantile(q) for q in qs]
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            h.add(line)
            for p in p2:
                p.add(line)
        for q, p in zip(qs, p2):
            print("q=%g  P2=%.6g  histogram=%.6g" % (q, p.value(), h.quantile(q)))
        print("n=%d  memory: P2 %d numbers each, histogram %d numbers"
              % (h.n, 15, h.memory()))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
