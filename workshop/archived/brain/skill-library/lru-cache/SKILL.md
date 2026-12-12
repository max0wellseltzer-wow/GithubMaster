---
name: lru-cache
description: Bounded least-recently-used cache with optional TTL expiry (injectable clock), hit/miss/eviction/expiration stats, and a memoize decorator with a custom key function. Use this whenever Max wants to cache API responses, quotes, bars, lookups or expensive computations in memory, stop re-fetching the same symbol/endpoint, cap a dict that grows forever, expire stale data after N seconds, measure a cache hit rate, or asks "why is this called so many times?" / "can we cache this?". Pairs with backoff-retry, bloom-filter, consistent-hash, and speed-proof.
---

# lru-cache

An LRU cache keeps at most `capacity` items and, when full, throws out the one used longest ago. Adding a TTL also makes entries expire after a fixed number of seconds, so a cached quote can't go stale without anyone noticing. The memoize decorator wraps a function so each distinct key is computed once, and the stats show whether the cache is actually helping.

## The tool (ships with this skill)

`lru_cache.py` - pure stdlib, selftest 8/8:

```
from lru_cache import LRUCache, memoize
c = LRUCache(capacity=1000, ttl=60.0)          # ttl=None -> never expires
c.put("AAPL", quote); c.put("SPY", q2, ttl=5)  # per-entry ttl override; put returns the evicted key or None
c.get("AAPL", default=None); "AAPL" in c       # `in` does not touch stats or recency
c.stats()   # hits, misses, evictions, expirations, size, capacity, hit_rate
c.keys()    # least -> most recently used; c.purge_expired(); c.delete(k); c.clear()

@memoize(capacity=256, ttl=300, key=lambda sym, **kw: sym.upper())
def fetch(sym, **kw): ...
fetch.cache.stats()

python lru_cache.py --selftest   # 2,000 random ops match a brute-force list LRU (648 evictions)
```

- `capacity` must be an int >= 1 (0, negatives, floats, bools rejected); `ttl` must be > 0 or None.
- `clock` defaults to `time.monotonic`; pass a fake clock in tests. An entry is expired once `clock() >= put_time + ttl`.
- memoize's default key is `(args, sorted kwargs)`; all arguments must be hashable, or pass `key=`. `None` results are cached too.

## Uses and limits

Use it to stop hammering a rate-limited API for the same symbol, to bound a lookup dict in a long-running poller, or to memoize a pure but slow function in a backtest loop. Pair with backoff-retry so a miss that hits the network retries politely. Limits: single process, in memory only (lost on restart), not thread-safe (wrap calls in a lock if threads share it), and expired entries are removed lazily (on access, on eviction, or via `purge_expired`). Don't memoize functions with side effects or ones whose answer depends on time unless you set a TTL.
