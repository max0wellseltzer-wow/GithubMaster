---
name: bloom-filter
description: Test set membership in tiny fixed memory with a Bloom filter - "definitely not seen" or "probably seen" - with zero false negatives and a false-positive rate you choose up front, sized automatically from expected item count. Use this whenever Max needs "have I seen this before?" over a huge stream or dataset (dedup, skip already-processed items, pre-check before an expensive lookup) without storing every item. Pairs with hyperloglog (count distinct) and lru-cache.
---

# bloom-filter

To remember every item you've seen, you normally store them all. A Bloom filter stores a fixed bit array instead, with each item setting k bits. If any of an item's bits is unset, it was never added, so there are no false negatives. If all are set, it was probably added, with a false-positive rate you choose. You get about 1% false positives for under 10 bits per item, whatever the items look like.

## The tool (ships with this skill)

`bloom.py` - pure stdlib (sha256 double hashing), selftest 6/6:

```
from bloom import BloomFilter
bf = BloomFilter.for_capacity(n=100_000, fp_rate=0.01)   # sizes bits and hash count for you
bf.add(key); key in bf
bf.union(other_bf); bf.expected_fp_rate()
python bloom.py --selftest   # 0 false negatives; measured fp 0.9% vs 1% target
```

## Uses and limits

Use it to dedup a big stream, skip work already done ("processed this symbol-day?"), or cheaply rule out a slow database or API call. You can't delete items or list them back out. If you add far more than `n` items, the false-positive rate climbs past your target, so size it with headroom. To COUNT how many distinct items there are, use `hyperloglog` instead.
