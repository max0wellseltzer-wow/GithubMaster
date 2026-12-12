"""ring_buffer.py - fixed-size circular buffer + O(1) streaming rolling-window stats (pure stdlib).

RingBuffer(capacity)  - append overwrites the oldest when full (returns the evicted item).
RollingStats(window)  - per update O(1) amortized: rolling sum (Neumaier-compensated),
                        mean and variance (Welford add / slide update), min/max via
                        monotonic deques. Every `recompute_every` slides it recomputes
                        sum/mean/M2 exactly from the window (math.fsum, two-pass), which
                        bounds float drift; amortized cost stays O(1).

    rs = RollingStats(20)
    for x in prices: rs.push(x); rs.mean, rs.variance(), rs.std(), rs.min, rs.max, rs.sum

    python ring_buffer.py --selftest
"""
import collections
import math
import random
import sys


class RingBuffer:
    """Fixed-capacity circular buffer, oldest -> newest iteration."""

    __slots__ = ("capacity", "_data", "_start", "_size")

    def __init__(self, capacity):
        if not isinstance(capacity, int) or capacity < 1:
            raise ValueError(f"capacity must be an int >= 1, got {capacity!r}")
        self.capacity = capacity
        self._data = [None] * capacity
        self._start = 0
        self._size = 0

    def append(self, x):
        """Add x; if full, overwrite and return the oldest item (else return None)."""
        cap = self.capacity
        if self._size < cap:
            self._data[(self._start + self._size) % cap] = x
            self._size += 1
            return None
        old = self._data[self._start]
        self._data[self._start] = x
        self._start = (self._start + 1) % cap
        return old

    @property
    def full(self):
        return self._size == self.capacity

    def __len__(self):
        return self._size

    def __getitem__(self, i):
        """0 = oldest, -1 = newest."""
        if i < 0:
            i += self._size
        if not 0 <= i < self._size:
            raise IndexError("ring buffer index out of range")
        return self._data[(self._start + i) % self.capacity]

    def __iter__(self):
        for i in range(self._size):
            yield self._data[(self._start + i) % self.capacity]

    def to_list(self):
        return list(self)

    def oldest(self):
        return self[0]

    def newest(self):
        return self[-1]


class RollingStats:
    """Rolling sum / mean / variance / min / max over the last `window` values."""

    def __init__(self, window, recompute_every=None):
        if not isinstance(window, int) or window < 1:
            raise ValueError(f"window must be an int >= 1, got {window!r}")
        self.window = window
        self.buf = RingBuffer(window)
        self.recompute_every = max(window, 1024) if recompute_every is None else recompute_every
        self._n = 0
        self._mean = 0.0
        self._m2 = 0.0
        self._sum = 0.0
        self._comp = 0.0          # Neumaier compensation for _sum
        self._shift = 0.0         # K: internal stats are of (x - K); K re-centred on recompute
        self._i = 0              # index of the next value pushed
        self._since = 0           # slides since last exact recompute
        self._minq = collections.deque()   # (idx, value), values increasing
        self._maxq = collections.deque()   # (idx, value), values decreasing

    def _kadd(self, x):
        s = self._sum
        t = s + x
        if abs(s) >= abs(x):
            self._comp += (s - t) + x
        else:
            self._comp += (x - t) + s
        self._sum = t

    def push(self, x):
        x = float(x)
        if x != x or x in (math.inf, -math.inf):
            raise ValueError(f"non-finite value {x!r}")
        raw_x = x
        old = self.buf.append(x)
        if self._i == 0:
            self._shift = x          # work in a shifted frame: values near 1e9 become O(noise)
        k = self._shift
        x = raw_x - k
        if old is None and self._n < self.window:   # still filling
            self._n += 1
            d = x - self._mean
            self._mean += d / self._n
            self._m2 += d * (x - self._mean)
            self._kadd(x)
        else:                                        # slide: x replaces old, n fixed
            old = old - k
            n = self._n
            old_mean = self._mean
            self._mean = old_mean + (x - old) / n
            self._m2 += (x - old) * (x - self._mean + old - old_mean)
            self._kadd(x)
            self._kadd(-old)
            self._since += 1
            if self.recompute_every and self._since >= self.recompute_every:
                self.recompute()
        x = raw_x
        i = self._i
        self._i += 1
        lo = i - self.window
        q = self._minq
        while q and q[-1][1] >= x:
            q.pop()
        q.append((i, x))
        if q[0][0] <= lo:
            q.popleft()
        q = self._maxq
        while q and q[-1][1] <= x:
            q.pop()
        q.append((i, x))
        if q[0][0] <= lo:
            q.popleft()

    def extend(self, xs):
        for x in xs:
            self.push(x)

    def recompute(self):
        """Exact two-pass recompute of sum/mean/M2 from the window contents (re-centres the shift)."""
        vals = self.buf.to_list()
        n = len(vals)
        self._n = n
        if not n:
            return
        m = math.fsum(vals) / n
        self._shift = m
        d = [v - m for v in vals]
        self._sum = math.fsum(d)
        self._comp = 0.0
        self._mean = self._sum / n
        mm = self._mean
        self._m2 = math.fsum((e - mm) * (e - mm) for e in d)
        self._since = 0

    # -- results
    def __len__(self):
        return self._n

    @property
    def full(self):
        return self._n == self.window

    @property
    def sum(self):
        return self._n * self._shift + (self._sum + self._comp)

    @property
    def mean(self):
        if not self._n:
            raise ValueError("no values yet")
        return self._shift + self._mean

    def variance(self, ddof=1):
        if self._n - ddof <= 0:
            raise ValueError(f"need more than {ddof} values for variance with ddof={ddof}")
        return max(self._m2, 0.0) / (self._n - ddof)

    def std(self, ddof=1):
        return math.sqrt(self.variance(ddof))

    @property
    def min(self):
        if not self._minq:
            raise ValueError("no values yet")
        return self._minq[0][1]

    @property
    def max(self):
        if not self._maxq:
            raise ValueError("no values yet")
        return self._maxq[0][1]


# ---------------------------------------------------------------- selftest

def _exact(vals):
    n = len(vals)
    s = math.fsum(vals)
    m = s / n
    v = math.fsum((x - m) * (x - m) for x in vals) / (n - 1) if n > 1 else None
    return s, m, v


def _selftest():
    ok_all = True

    def report(name, ok, detail):
        nonlocal ok_all
        ok_all &= bool(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")

    rng = random.Random(20261015)

    # 1. matches brute-force window stats on 5000 random values, several windows (incl. partial)
    data = [rng.uniform(-100, 100) for _ in range(5000)]
    worst = 0.0
    mm_bad = 0
    checks = 0
    for w in (1, 2, 7, 64, 500):
        rs = RollingStats(w, recompute_every=0)    # 0 = never recompute: test the O(1) path alone
        for k, x in enumerate(data):
            rs.push(x)
            win = data[max(0, k - w + 1):k + 1]
            s, m, v = _exact(win)
            errs = [abs(rs.sum - s) / (1 + abs(s)), abs(rs.mean - m) / (1 + abs(m))]
            if v is not None:
                errs.append(abs(rs.variance() - v) / (1 + v))
            worst = max(worst, *errs)
            if rs.min != min(win) or rs.max != max(win) or len(rs) != len(win):
                mm_bad += 1
            checks += 1
    report("matches_bruteforce_windows", worst < 1e-9 and mm_bad == 0,
           f"{checks} window checks (w=1,2,7,64,500), max rel err sum/mean/var={worst:.2e} (<1e-9), "
           f"min/max/len mismatches={mm_bad}")

    # 2. drift over 200,000 updates of 1e9 + noise vs exact recompute
    w = 50
    rs = RollingStats(w)                    # default periodic recompute
    raw = RollingStats(w, recompute_every=0)  # pure Welford slide, no recompute
    rng2 = random.Random(7)
    worst_v = worst_m = worst_raw = 0.0
    for k in range(200_000):
        x = 1e9 + rng2.gauss(0, 1.0)
        rs.push(x)
        raw.push(x)
        if k % 4999 == 0 and k >= w:
            s, m, v = _exact(rs.buf.to_list())
            worst_v = max(worst_v, abs(rs.variance() - v) / v)
            worst_m = max(worst_m, abs(rs.mean - m) / m)
            worst_raw = max(worst_raw, abs(raw.variance() - v) / v)
    report("drift_bounded_200k_large_offset", worst_v < 1e-10 and worst_m < 1e-14,
           f"values 1e9+N(0,1), w={w}: max rel var err={worst_v:.2e} (<1e-10), mean err={worst_m:.2e}; "
           f"without recompute var err={worst_raw:.2e}")

    # 3. min/max with heavy duplicates
    dup = [rng.randint(0, 4) for _ in range(5000)]
    bad = 0
    for w in (1, 3, 10, 41):
        rs = RollingStats(w)
        for k, x in enumerate(dup):
            rs.push(x)
            win = dup[max(0, k - w + 1):k + 1]
            if rs.min != min(win) or rs.max != max(win):
                bad += 1
    report("min_max_duplicates", bad == 0, f"4 windows x 5000 values in 0..4, mismatches={bad}")

    # 4. partial window before full
    rs = RollingStats(5)
    rs.extend([3, 1, 4])
    ok = (len(rs) == 3 and not rs.full and rs.sum == 8 and abs(rs.mean - 8 / 3) < 1e-15
          and abs(rs.variance() - _exact([3, 1, 4])[2]) < 1e-12 and rs.min == 1 and rs.max == 4)
    report("partial_window", ok, f"after 3 of 5: n={len(rs)} sum={rs.sum} mean={rs.mean:.6f} "
           f"var={rs.variance():.6f} min={rs.min} max={rs.max}")

    # 5. ring buffer overwrites oldest
    rb = RingBuffer(4)
    ev = [rb.append(i) for i in range(10)]
    ok = (rb.to_list() == [6, 7, 8, 9] and ev == [None] * 4 + [0, 1, 2, 3, 4, 5]
          and rb.oldest() == 6 and rb.newest() == 9 and rb[-2] == 8 and rb.full)
    report("ring_overwrites_oldest", ok, f"cap 4 after 0..9: {rb.to_list()}, evicted {ev[4:]}")

    # 6. planted bad inputs rejected
    bads = [
        ("window=0", lambda: RollingStats(0)),
        ("window=-3", lambda: RollingStats(-3)),
        ("window=2.5", lambda: RollingStats(2.5)),
        ("capacity=0", lambda: RingBuffer(0)),
        ("push NaN", lambda: RollingStats(3).push(float("nan"))),
        ("variance n=1", lambda: (lambda r: (r.push(1.0), r.variance()))(RollingStats(3))),
        ("mean empty", lambda: RollingStats(3).mean),
    ]
    caught = []
    for name, fn in bads:
        try:
            fn()
        except ValueError:
            caught.append(name)
    report("bad_inputs_rejected", len(caught) == len(bads),
           f"{len(caught)}/{len(bads)} planted bad inputs raised ValueError")

    # 7. window=1 degenerate: variance(ddof=0)=0, min=max=last
    rs = RollingStats(1)
    rs.extend([5.0, -2.0, 9.0])
    ok = rs.sum == 9.0 and rs.variance(ddof=0) == 0.0 and rs.min == rs.max == 9.0
    report("window_one", ok, f"sum={rs.sum} var0={rs.variance(ddof=0)} min={rs.min} max={rs.max}")

    return ok_all


def main(argv):
    if not argv or "--selftest" in argv:
        return 0 if _selftest() else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
