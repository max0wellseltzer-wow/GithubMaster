---
name: count-min-sketch
description: Count how often each item appears in a huge stream using a fixed-size Count-Min Sketch that never undercounts and overcounts by at most epsilon*N with probability 1-delta. Use this whenever Max wants per-item frequencies, top talkers, heavy hitters, "how many times did X show up", most-traded symbols, most-frequent tokens/IPs/events/error codes, or any counting job where an exact Counter/dict would be too big for memory (millions of distinct keys, this 3.9 GB PC), or wants to merge counts from several files or workers. Pairs with hyperloglog, bloom-filter, and reservoir-sample.
---

# count-min-sketch

A Count-Min Sketch is a small grid of counters: each item bumps one counter per row, and its count is read back as the smallest of those counters. Collisions can only add, so the answer is never too low, and the size you pick sets how far too high it can be. You get approximate per-item counts over an endless stream in memory that does not grow with the number of distinct items.

## The tool (ships with this skill)

`count_min.py` - pure stdlib, selftest 8/8:

```
from count_min import CountMinSketch
cms = CountMinSketch(epsilon=0.001, delta=0.01); cms.add("AAPL"); cms.add("MSFT", 5)
cms.estimate("MSFT"); cms.merge(other_cms); cms.heavy_hitters(candidates, threshold=1000)
python count_min.py --selftest   # 20000-item Zipf stream: 0 undercounts, max overcount 80 vs bound eps*N=200
```

- width = ceil(e/epsilon), depth = ceil(ln(1/delta)); memory = width*depth ints (eps=0.001, delta=0.01 -> 2719 x 5).
- Guarantee: true <= estimate <= true + epsilon*N with probability 1-delta per query (N = total added). Rows use sha256-derived hashes, so results are reproducible across runs.
- merge() needs identical epsilon/delta/seed and equals one sketch over the combined stream; counts are insert-only (negative counts rejected).

## Uses and limits

Use it for streaming top-K/heavy-hitter screens, per-symbol tick or trade counts across many days, token or log-event frequencies, and sharded counting merged at the end. Main caveat: the error is relative to the whole stream total N, so rare items get meaningless estimates; it answers "about how many" for frequent items, and heavy_hitters needs you to supply candidate keys (the sketch does not store them). Unlike hyperloglog, which counts how many DISTINCT items there are, and bloom-filter, which only answers "seen or not", this estimates how many times EACH item appeared.
