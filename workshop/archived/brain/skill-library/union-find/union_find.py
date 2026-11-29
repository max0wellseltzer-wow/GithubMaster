"""Disjoint-set union (union-find) with path compression and union by size.

Keeps a partition of arbitrary hashable items into groups and answers "are a and
b in the same group?" in near-constant amortized time (inverse-Ackermann), while
merging groups as new "same-as" facts arrive. Items are created lazily the first
time they are seen. Offers union(a, b), find(x), connected(a, b), size(x),
component_count, groups(), and cluster(pairs) - the one-call helper for dedup /
entity merging: give it (a, b) pairs that are known to be the same thing and it
returns the clusters (transitively closed: a~b and b~c puts a, b, c together).
Why: merge ticker aliases / duplicate records / matched market entities without
re-running a graph search every time a new link appears.

Usage:
    from union_find import UnionFind, cluster
    uf = UnionFind(); uf.union("BTC", "XBT"); uf.connected("XBT", "BTC")  # True
    uf.groups()                                        # [['BTC', 'XBT']]
    cluster([("a", "b"), ("b", "c"), ("x", "y")], items=["z"])  # [['a','b','c'], ['x','y'], ['z']]
    python union_find.py pairs.json                    # JSON [[a, b], ...] -> clusters
    python union_find.py --selftest
"""
import json
import math
import random
import sys
from collections import deque


def _key(x):
    return (type(x).__name__, str(x))


class UnionFind:
    """Disjoint sets over hashable items; lazily adds items on first touch."""

    def __init__(self, items=()):
        self._parent = {}
        self._size = {}
        self.component_count = 0
        for x in items:
            self.add(x)

    def add(self, x):
        hash(x)                                   # TypeError for unhashable items
        if x not in self._parent:
            self._parent[x] = x
            self._size[x] = 1
            self.component_count += 1
        return x

    def __contains__(self, x):
        return x in self._parent

    def __len__(self):
        return len(self._parent)

    def find(self, x):
        """Root of x's set (adds x if new). Iterative, with full path compression."""
        self.add(x)
        parent = self._parent
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    def union(self, a, b):
        """Merge the sets of a and b. Returns True if they were separate."""
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self._size[ra] < self._size[rb]:
            ra, rb = rb, ra
        self._parent[rb] = ra
        self._size[ra] += self._size[rb]
        del self._size[rb]
        self.component_count -= 1
        return True

    def connected(self, a, b):
        return self.find(a) == self.find(b)

    def size(self, x):
        """Size of x's component."""
        return self._size[self.find(x)]

    def component_sizes(self):
        """Sizes of all components, largest first."""
        return sorted(self._size.values(), reverse=True)

    def groups(self):
        """All components as sorted lists, largest first then by first member."""
        by_root = {}
        for x in self._parent:
            by_root.setdefault(self.find(x), []).append(x)
        gs = [sorted(g, key=_key) for g in by_root.values()]
        gs.sort(key=lambda g: (-len(g), _key(g[0])))
        return gs

    def depth(self, x):
        """Current tree depth of x (0 for a root); for checking the balance guarantee."""
        d = 0
        while self._parent[x] != x:
            x = self._parent[x]
            d += 1
        return d


def cluster(pairs, items=()):
    """Cluster items given 'same-as' pairs; `items` adds singletons. Returns groups()."""
    uf = UnionFind(items)
    for i, p in enumerate(pairs):
        try:
            a, b = p
        except (TypeError, ValueError):
            raise ValueError("pair #%d must be exactly two items, got %r" % (i, p))
        uf.union(a, b)
    return uf.groups()


# ----------------------------------------------------------------- selftest
def _bfs_components(n, edges):
    adj = {i: [] for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    seen, comps = set(), []
    for s in range(n):
        if s in seen:
            continue
        seen.add(s)
        comp, q = [s], deque([s])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in seen:
                    seen.add(v)
                    comp.append(v)
                    q.append(v)
        comps.append(frozenset(comp))
    return comps


def _selftest():
    results = []

    def check(desc, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + desc)

    rng = random.Random(5)
    ok, total_pairs = True, 0
    for _ in range(50):
        n = rng.randint(1, 300)
        m = rng.randint(0, int(1.2 * n))
        edges = [(rng.randrange(n), rng.randrange(n)) for _ in range(m)]
        uf = UnionFind(range(n))
        for a, b in edges:
            uf.union(a, b)
        ref = _bfs_components(n, edges)
        ok &= set(frozenset(g) for g in uf.groups()) == set(ref)
        ok &= uf.component_count == len(ref)
        ok &= uf.component_sizes() == sorted((len(c) for c in ref), reverse=True)
        # connected() agrees with BFS on random pairs
        comp_of = {v: i for i, c in enumerate(ref) for v in c}
        for _ in range(40):
            a, b = rng.randrange(n), rng.randrange(n)
            ok &= uf.connected(a, b) == (comp_of[a] == comp_of[b])
            total_pairs += 1
    check("50 random graphs: groups, component count, sizes and %d connected() queries "
          "match BFS" % total_pairs, ok)

    n = 4096
    uf = UnionFind(range(n))
    reps = list(range(n))
    while len(reps) > 1:                          # union ROOTS only: no path compression happens
        nxt = []
        for i in range(0, len(reps), 2):
            uf.union(reps[i], reps[i + 1])
            nxt.append(uf._parent[reps[i]] if uf._parent[reps[i]] != reps[i] else reps[i])
        reps = nxt
    for extra in range(n, n + 200):               # small-into-big, small item passed FIRST
        uf.union(extra, reps[0])
    maxd = max(uf.depth(x) for x in range(n + 200))
    check("union by size keeps trees shallow without compression: max depth %d <= log2(%d)=%d"
          % (maxd, n + 200, int(math.log2(n + 200))), maxd <= math.log2(n + 200) and maxd >= 12)

    deep = max(range(n), key=uf.depth)
    before = uf.depth(deep)
    root = uf.find(deep)
    check("path compression: find() on a depth-%d node leaves it pointing straight at its root"
          % before, before >= 12 and uf.depth(deep) == 1 and uf._parent[deep] == root
          and uf.size(deep) == n + 200)

    uf = UnionFind()
    r1 = uf.union(("NYSE", "BRK.B"), ("NASDAQ", "BRK/B"))
    r2 = uf.union(("NASDAQ", "BRK/B"), ("NYSE", "BRK.B"))
    check("lazy creation with tuple items; second identical union returns False; size=2",
          r1 is True and r2 is False and len(uf) == 2 and uf.size(("NYSE", "BRK.B")) == 2
          and uf.connected("solo", "solo") and len(uf) == 3)

    got = cluster([("a", "b"), ("b", "c"), ("x", "y"), ("c", "a")], items=["z"])
    check("cluster() dedup example: %s" % got, got == [["a", "b", "c"], ["x", "y"], ["z"]])

    pairs = [(rng.randrange(200), rng.randrange(200)) for _ in range(150)]
    clusters = cluster(pairs, items=range(200))
    ref = set(_bfs_components(200, pairs))
    check("cluster() on 150 random same-as pairs over 200 items == BFS components (%d clusters)"
          % len(clusters), set(frozenset(c) for c in clusters) == ref)

    rejected = 0
    for bad in (lambda: UnionFind().find(["unhashable"]),
                lambda: UnionFind().union({"a": 1}, "b")):
        try:
            bad()
        except TypeError:
            rejected += 1
    for bad in (lambda: cluster([("a", "b", "c")]), lambda: cluster([("a",)]), lambda: cluster([5])):
        try:
            bad()
        except ValueError:
            rejected += 1
    check("rejects unhashable items (TypeError) and malformed pairs (ValueError): %d/5 raised"
          % rejected, rejected == 5)

    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        ok = _selftest()
        print("selftest %s" % ("OK" if ok else "FAILED"))
        return 0 if ok else 1
    with open(argv[0], encoding="utf-8") as f:
        pairs = [tuple(p) for p in json.load(f)]
    for g in cluster(pairs):
        print("%d: %s" % (len(g), ", ".join(map(str, g))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
