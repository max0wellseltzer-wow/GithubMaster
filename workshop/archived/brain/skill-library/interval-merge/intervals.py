"""intervals.py - merge, intersect, sweep-line overlap, gaps/coverage, point queries.

Intervals are (start, end) pairs of numbers (ints, floats, or epoch seconds).
CONVENTION (the `closed` flag on every function, default False):
  half-open [start, end)  closed=False  - [1,3) and [3,5) touch but do NOT overlap;
                                          start == end is an empty interval (dropped).
  closed    [start, end]  closed=True   - [1,3] and [3,5] overlap at the point 3;
                                          start == end is a single point (kept).
  start > end is always rejected with ValueError.
merge() joins touching intervals in both conventions (their union is contiguous).

    from intervals import merge, intersect, max_overlap, gaps, coverage, IntervalIndex
    merge([(9, 12), (11, 16)])                  -> [(9, 16)]
    intersect(a_list, b_list)                   -> overlap of two schedules
    max_overlap(jobs)                           -> (peak_count, first_time_peak_reached)
    gaps(outages, lo, hi); coverage(x, lo, hi)  -> holes in / covered length of [lo, hi)
    IntervalIndex(sessions).contains(t)         -> bisect point query, O(log n)

    python intervals.py --selftest
"""
import bisect
import random
import sys


def _validate(intervals):
    out = []
    for iv in intervals:
        s, e = iv
        if s > e:
            raise ValueError(f"interval start > end: {iv!r}")
        out.append((s, e))
    return out


def merge(intervals, closed=False):
    """Union as sorted, disjoint, non-touching intervals."""
    ivs = sorted(_validate(intervals))
    if not closed:
        ivs = [iv for iv in ivs if iv[0] < iv[1]]
    out = []
    for s, e in ivs:
        if out and s <= out[-1][1]:
            if e > out[-1][1]:
                out[-1] = (out[-1][0], e)
        else:
            out.append((s, e))
    return out


def intersect(a, b, closed=False):
    """Intersection of two interval lists (each merged first)."""
    a, b = merge(a, closed), merge(b, closed)
    i = j = 0
    out = []
    while i < len(a) and j < len(b):
        s = max(a[i][0], b[j][0])
        e = min(a[i][1], b[j][1])
        if s < e or (closed and s == e):
            out.append((s, e))
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return out


def max_overlap(intervals, closed=False):
    """Sweep line. Returns (peak concurrent count, earliest time the peak is reached).

    Half-open: at a shared timestamp ends are processed before starts (touching = no overlap).
    Closed: starts before ends (touching = overlap at that instant). Empty input -> (0, None).
    """
    ivs = _validate(intervals)
    events = []
    for s, e in ivs:
        if not closed and s == e:
            continue
        # sort key: time, then order flag. half-open: end(0) before start(1); closed: start(0) before end(1)
        events.append((s, 0 if closed else 1, +1))
        events.append((e, 1 if closed else 0, -1))
    events.sort()
    cur = best = 0
    when = None
    for t, _, d in events:
        cur += d
        if cur > best:
            best, when = cur, t
    return best, when


def gaps(intervals, lo, hi, closed=False):
    """Uncovered sub-intervals of the window [lo, hi) (half-open window, as lengths matter)."""
    if lo > hi:
        raise ValueError(f"window lo > hi: {(lo, hi)!r}")
    out = []
    cur = lo
    for s, e in merge(intervals, closed):
        if e <= cur:
            continue
        if s >= hi:
            break
        if s > cur:
            out.append((cur, s))
        cur = max(cur, e)
        if cur >= hi:
            break
    if cur < hi:
        out.append((cur, hi))
    return out


def coverage(intervals, lo, hi, closed=False):
    """Covered length inside [lo, hi). Endpoints have zero length, so convention only affects
    which zero-length intervals exist; the measure is the same."""
    return (hi - lo) - sum(e - s for s, e in gaps(intervals, lo, hi, closed))


class IntervalIndex:
    """Point-in-union query via bisect over merged starts. Build O(n log n), query O(log n)."""

    def __init__(self, intervals, closed=False):
        self.closed = closed
        self.merged = merge(intervals, closed)
        self._starts = [s for s, _ in self.merged]

    def find(self, x):
        """The merged interval containing x, or None."""
        i = bisect.bisect_right(self._starts, x) - 1
        if i < 0:
            return None
        s, e = self.merged[i]
        inside = x <= e if self.closed else x < e
        return (s, e) if inside else None

    def contains(self, x):
        return self.find(x) is not None


# ----------------------------------------------------------------------------- selftest

def _rand_ivs(rng, n, span=60, maxlen=12):
    out = []
    for _ in range(n):
        s = rng.randrange(span)
        out.append((s, s + rng.randrange(0, maxlen)))
    return out


def _cells(ivs):
    """Brute: set of unit cells [t, t+1) covered by half-open integer intervals."""
    c = set()
    for s, e in ivs:
        c.update(range(s, e))
    return c


def _points(ivs):
    """Brute: set of integer points covered by closed intervals."""
    c = set()
    for s, e in ivs:
        c.update(range(s, e + 1))
    return c


def _selftest():
    results = []

    def check(name, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + name)

    rng = random.Random(11)
    trials = 400

    # 1. merge vs brute force (half-open cells and closed points), plus disjoint/sorted shape
    ok = True
    for _ in range(trials):
        ivs = _rand_ivs(rng, rng.randrange(0, 15))
        m = merge(ivs)
        ok &= _cells(m) == _cells(ivs)
        ok &= all(m[k][1] < m[k + 1][0] for k in range(len(m) - 1))
        mc = merge(ivs, closed=True)
        ok &= _points(mc) == _points(ivs)
        ok &= all(mc[k][1] < mc[k + 1][0] for k in range(len(mc) - 1))
    check(f"merge_vs_bruteforce ({trials} random lists, both conventions)", ok)

    # 2. max overlap vs brute force count at every integer time
    ok = True
    for _ in range(trials):
        ivs = _rand_ivs(rng, rng.randrange(1, 15))
        for closed in (False, True):
            cnt = {}
            for t in range(0, 80):
                cnt[t] = sum(1 for s, e in ivs if (s <= t <= e if closed else s <= t < e))
            peak = max(cnt.values())
            got, when = max_overlap(ivs, closed)
            ok &= got == peak
            if peak:
                ok &= when == min(t for t, v in cnt.items() if v == peak)
    check(f"max_overlap_vs_bruteforce ({trials} lists x2 conventions, count and time)", ok)

    # 3. coverage / gaps vs brute force inside random windows
    ok = True
    for _ in range(trials):
        ivs = _rand_ivs(rng, rng.randrange(0, 12))
        lo = rng.randrange(0, 40)
        hi = lo + rng.randrange(0, 40)
        window = set(range(lo, hi))
        ok &= coverage(ivs, lo, hi) == len(_cells(ivs) & window)
        ok &= _cells(gaps(ivs, lo, hi)) == window - _cells(ivs)
    check(f"coverage_gaps_vs_bruteforce ({trials} windows)", ok)

    # 4. intersect vs brute force
    ok = True
    for _ in range(trials):
        a, b = _rand_ivs(rng, rng.randrange(0, 8)), _rand_ivs(rng, rng.randrange(0, 8))
        ok &= _cells(intersect(a, b)) == _cells(a) & _cells(b)
        ok &= _points(intersect(a, b, closed=True)) == _points(a) & _points(b)
    check(f"intersect_vs_bruteforce ({trials} pairs, both conventions)", ok)

    # 5. touching endpoints: the convention is what decides
    t = [(1, 3), (3, 5)]
    ok = (max_overlap(t) == (1, 1) and max_overlap(t, closed=True) == (2, 3)
          and intersect([(1, 3)], [(3, 5)]) == [] and intersect([(1, 3)], [(3, 5)], closed=True) == [(3, 3)]
          and merge(t) == [(1, 5)] and merge(t, closed=True) == [(1, 5)]
          and not IntervalIndex([(1, 3)]).contains(3) and IntervalIndex([(1, 3)], closed=True).contains(3)
          and merge([(2, 2)]) == [] and merge([(2, 2)], closed=True) == [(2, 2)])
    check("touching_endpoints_half_open_vs_closed", ok)

    # 6. point query via bisect vs brute force (half-open and closed)
    ok = True
    for _ in range(trials):
        ivs = _rand_ivs(rng, rng.randrange(0, 12))
        ho, cl = IntervalIndex(ivs), IntervalIndex(ivs, closed=True)
        for x in range(-2, 75):
            ok &= ho.contains(x) == any(s <= x < e for s, e in ivs)
            ok &= cl.contains(x) == any(s <= x <= e for s, e in ivs)
    check("point_query_bisect_vs_bruteforce", ok)

    # 7. planted bad input: start > end rejected everywhere
    bad = [(1, 4), (9, 2)]
    rejected = 0
    for fn in (lambda: merge(bad), lambda: max_overlap(bad), lambda: intersect(bad, [(0, 1)]),
               lambda: gaps(bad, 0, 10), lambda: IntervalIndex(bad), lambda: coverage(bad, 0, 5)):
        try:
            fn()
        except ValueError:
            rejected += 1
    check(f"rejects_start_gt_end ({rejected}/6 entry points)", rejected == 6)

    # 8. floats / trading-session example
    sess = [(9.5, 16.0), (4.0, 9.5), (16.0, 20.0)]
    ok = (merge(sess) == [(4.0, 20.0)] and gaps(sess, 0.0, 24.0) == [(0.0, 4.0), (20.0, 24.0)]
          and coverage(sess, 0.0, 24.0) == 16.0 and max_overlap([]) == (0, None))
    check("float_sessions_example", ok)

    print(f"{sum(results)}/{len(results)} checks passed")
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
