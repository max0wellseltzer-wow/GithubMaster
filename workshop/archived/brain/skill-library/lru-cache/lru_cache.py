"""lru_cache.py - bounded LRU cache with optional TTL, stats, and a memoize decorator.

Pure stdlib. OrderedDict keeps keys in recency order (front = least recently used).
TTL uses an injectable clock (default time.monotonic) so tests can drive time by hand.

    from lru_cache import LRUCache, memoize
    c = LRUCache(capacity=1000, ttl=60.0)        # ttl=None -> entries never expire
    c.put("AAPL", quote); c.get("AAPL")           # get returns default on miss/expired
    c.stats()  # {'hits','misses','evictions','expirations','size','capacity','hit_rate'}

    @memoize(capacity=256, ttl=300, key=lambda sym, **kw: sym.upper())
    def fetch(sym, **kw): ...
    fetch.cache.stats()

    python lru_cache.py --selftest
"""
import random
import sys
import time
from collections import OrderedDict

_MISSING = object()


def _check_ttl(ttl):
    if ttl is None:
        return None
    if isinstance(ttl, bool) or not isinstance(ttl, (int, float)) or not ttl > 0:
        raise ValueError(f"ttl must be a positive number or None, got {ttl!r}")
    return float(ttl)


class LRUCache:
    """Least-recently-used cache. get() and put() both count as a use."""

    def __init__(self, capacity, ttl=None, clock=time.monotonic):
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1:
            raise ValueError(f"capacity must be an int >= 1, got {capacity!r}")
        self.capacity = capacity
        self.ttl = _check_ttl(ttl)
        self.clock = clock
        self._d = OrderedDict()  # key -> (value, expires_at or None)
        self.hits = self.misses = self.evictions = self.expirations = 0

    def _expired(self, exp):
        return exp is not None and self.clock() >= exp

    def get(self, key, default=None):
        item = self._d.get(key, _MISSING)
        if item is _MISSING:
            self.misses += 1
            return default
        value, exp = item
        if self._expired(exp):
            del self._d[key]
            self.expirations += 1
            self.misses += 1
            return default
        self._d.move_to_end(key)
        self.hits += 1
        return value

    def put(self, key, value, ttl=_MISSING):
        """Insert/update key. ttl overrides the cache default for this entry (None = never)."""
        t = self.ttl if ttl is _MISSING else _check_ttl(ttl)
        exp = None if t is None else self.clock() + t
        if key in self._d:
            self._d[key] = (value, exp)
            self._d.move_to_end(key)
            return None
        evicted = None
        if len(self._d) >= self.capacity:
            evicted, (_, old_exp) = self._d.popitem(last=False)
            if self._expired(old_exp):
                self.expirations += 1
            else:
                self.evictions += 1
        self._d[key] = (value, exp)
        return evicted  # key pushed out, or None

    def delete(self, key):
        return self._d.pop(key, _MISSING) is not _MISSING

    def purge_expired(self):
        dead = [k for k, (_, exp) in self._d.items() if self._expired(exp)]
        for k in dead:
            del self._d[k]
        self.expirations += len(dead)
        return len(dead)

    def clear(self):
        self._d.clear()

    def __contains__(self, key):  # no stats, no recency change
        item = self._d.get(key, _MISSING)
        return item is not _MISSING and not self._expired(item[1])

    def __len__(self):
        return len(self._d)

    def keys(self):
        """Keys from least to most recently used (may include not-yet-purged expired keys)."""
        return list(self._d.keys())

    def stats(self):
        total = self.hits + self.misses
        return {"hits": self.hits, "misses": self.misses, "evictions": self.evictions,
                "expirations": self.expirations, "size": len(self._d),
                "capacity": self.capacity, "hit_rate": (self.hits / total) if total else 0.0}


def _default_key(*args, **kwargs):
    return (args, tuple(sorted(kwargs.items()))) if kwargs else args


def memoize(capacity=128, ttl=None, key=None, clock=time.monotonic):
    """Decorator: cache results in an LRUCache. key(*args, **kwargs) -> hashable cache key."""
    keyfn = key or _default_key

    def deco(fn):
        cache = LRUCache(capacity, ttl=ttl, clock=clock)

        def wrapper(*args, **kwargs):
            k = keyfn(*args, **kwargs)
            v = cache.get(k, _MISSING)
            if v is _MISSING:
                v = fn(*args, **kwargs)
                cache.put(k, v)
            return v

        wrapper.cache = cache
        wrapper.__name__ = getattr(fn, "__name__", "memoized")
        wrapper.__doc__ = fn.__doc__
        wrapper.__wrapped__ = fn
        return wrapper

    return deco


# ----------------------------------------------------------------------------- selftest

class _FakeClock:
    def __init__(self, t=0.0):
        self.t = t

    def __call__(self):
        return self.t


class _RefLRU:
    """Brute-force reference: a plain list in recency order."""

    def __init__(self, cap):
        self.cap, self.order, self.vals, self.evictions = cap, [], {}, 0

    def get(self, k):
        if k not in self.vals:
            return None
        self.order.remove(k)
        self.order.append(k)
        return self.vals[k]

    def put(self, k, v):
        if k in self.vals:
            self.order.remove(k)
        elif len(self.order) >= self.cap:
            old = self.order.pop(0)
            del self.vals[old]
            self.evictions += 1
        self.order.append(k)
        self.vals[k] = v


def _selftest():
    results = []

    def check(name, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + name)

    # 1. 2,000 random ops vs brute-force reference (values, order, eviction count)
    rng = random.Random(7)
    c, ref = LRUCache(7), _RefLRU(7)
    ok, nget = True, 0
    for i in range(2000):
        k = rng.randrange(20)
        if rng.random() < 0.5:
            nget += 1
            if c.get(k) != ref.get(k):
                ok = False
        else:
            c.put(k, i)
            ref.put(k, i)
        if c.keys() != ref.order:
            ok = False
    ok = ok and c.evictions == ref.evictions
    check(f"reference_2000_ops (gets={nget} evictions={c.evictions} hits={c.hits})", ok)

    # 2. TTL expiry with a fake clock (default ttl and per-entry override)
    clk = _FakeClock(100.0)
    t = LRUCache(4, ttl=10, clock=clk)
    t.put("a", 1)
    t.put("b", 2, ttl=None)
    clk.t = 109.9
    ok = t.get("a") == 1 and "a" in t
    clk.t = 110.0
    ok = ok and "a" not in t and t.get("a") is None and t.get("b") == 2 and t.expirations == 1
    t.put("c", 3, ttl=1)
    clk.t = 200.0
    ok = ok and t.purge_expired() == 1 and t.keys() == ["b"]
    check("ttl_expiry_fake_clock", ok)

    # 3. stats exact on a scripted sequence
    s = LRUCache(2)
    s.put(1, "x"); s.put(2, "y"); s.get(1); s.get(3); s.put(3, "z")  # evicts 2
    s.get(2); s.get(1); s.get(3)
    st = s.stats()
    check(f"stats_correct ({st['hits']}h/{st['misses']}m/{st['evictions']}e)",
          st["hits"] == 3 and st["misses"] == 2 and st["evictions"] == 1
          and st["size"] == 2 and abs(st["hit_rate"] - 0.6) < 1e-12 and s.keys() == [1, 3])

    # 4. planted bad input: capacity 0 / negative / float / bool rejected
    bad = 0
    for cap in (0, -1, -100, 2.5, True, None):
        try:
            LRUCache(cap)
        except ValueError:
            bad += 1
    check(f"rejects_bad_capacity ({bad}/6 rejected)", bad == 6)

    # 5. planted bad ttl rejected
    bad = 0
    for tt in (0, -5, "10", True):
        try:
            LRUCache(3, ttl=tt)
        except ValueError:
            bad += 1
    check(f"rejects_bad_ttl ({bad}/4 rejected)", bad == 4)

    # 6. memoize calls the function exactly once per key (None results cached too)
    calls = {}

    @memoize(capacity=50)
    def sq(x):
        calls[x] = calls.get(x, 0) + 1
        return None if x == 0 else x * x

    for _ in range(5):
        for x in range(10):
            sq(x)
    check("memoize_once_per_key (10 keys x5 calls)",
          all(v == 1 for v in calls.values()) and len(calls) == 10
          and sq.cache.hits == 40 and sq.cache.misses == 10)

    # 7. memoize with key function and TTL re-computes after expiry
    clk2 = _FakeClock(0.0)
    n = [0]

    @memoize(capacity=8, ttl=5, key=lambda sym, **kw: sym.upper(), clock=clk2)
    def fetch(sym, **kw):
        n[0] += 1
        return sym.upper()

    fetch("aapl"); fetch("AAPL"); fetch("Aapl", fresh=True)
    first = n[0]
    clk2.t = 5.0
    fetch("aapl")
    check("memoize_key_fn_and_ttl", first == 1 and n[0] == 2)

    # 8. put returns the evicted key; update does not evict
    e = LRUCache(2)
    e.put("a", 1); e.put("b", 2)
    upd = e.put("a", 9)
    ev = e.put("c", 3)
    check("put_returns_evicted_key", upd is None and ev == "b" and e.get("a") == 9)

    print(f"{sum(results)}/{len(results)} checks passed")
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
