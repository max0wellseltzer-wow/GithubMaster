"""reservoir - draw a fair random sample of k items from a stream of unknown length, in one pass (backs reservoir-sample).

When data streams by and you can't hold it all (or don't know how long it is), reservoir sampling keeps exactly
k items such that every item seen had an equal k/n chance of ending up in the sample (Algorithm R). A weighted
variant (Efraimidis-Spirakis A-Res) samples with probability proportional to a weight. One pass, O(k) memory,
seeded for reproducibility. Pure stdlib.

    from reservoir import sample, weighted_sample
    sample(stream, k=100, seed=0)
    weighted_sample(((item, weight) for ...), k=10, seed=0)
    python reservoir.py --selftest
"""
from __future__ import annotations

import heapq
import random
import sys


def sample(stream, k: int, seed: int = 0) -> list:
    """Algorithm R: a uniform random sample of k items from an iterable of any (unknown) length."""
    if k < 0:
        raise ValueError("k must be >= 0")
    rng = random.Random(seed)
    res = []
    for i, item in enumerate(stream):
        if i < k:
            res.append(item)
        else:
            j = rng.randint(0, i)
            if j < k:
                res[j] = item
    return res


def weighted_sample(weighted_stream, k: int, seed: int = 0) -> list:
    """A-Res: sample k items with probability proportional to weight (weights must be > 0)."""
    rng = random.Random(seed)
    heap = []
    for item, w in weighted_stream:
        if w <= 0:
            raise ValueError("weights must be positive")
        key = rng.random() ** (1.0 / w)
        if len(heap) < k:
            heapq.heappush(heap, (key, id(item), item))
        elif key > heap[0][0]:
            heapq.heapreplace(heap, (key, id(item), item))
    return [it for _, _, it in heap]


def _selftest() -> bool:
    ok = {}
    s = sample(range(1000), 10, seed=1)
    ok["returns exactly k items"] = (len(s) == 10 and len(set(s)) == 10)
    ok["a stream shorter than k returns everything"] = (sorted(sample(range(3), 10)) == [0, 1, 2])
    ok["deterministic for a given seed"] = (sample(range(1000), 10, seed=1) == s)
    # uniformity: over many runs each of 20 items should appear ~k/n = 25% of the time
    counts = [0] * 20
    runs = 4000
    for r in range(runs):
        for x in sample(range(20), 5, seed=r):
            counts[x] += 1
    fracs = [c / runs for c in counts]
    ok["every item is equally likely (~25% each, within 4 pts)"] = all(abs(f - 0.25) < 0.04 for f in fracs)
    # weighted: a heavy item is picked far more often than a light one
    heavy = 0
    for r in range(2000):
        if "heavy" in weighted_sample([("light", 1.0), ("heavy", 9.0), ("mid", 3.0)], 1, seed=r):
            heavy += 1
    ok["weighted sampling favors heavy items (~9/13 = 69%)"] = (0.62 < heavy / 2000 < 0.76)
    bad = False
    try:
        weighted_sample([("x", 0.0)], 1)
    except ValueError:
        bad = True
    ok["a non-positive weight is rejected"] = bad
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
