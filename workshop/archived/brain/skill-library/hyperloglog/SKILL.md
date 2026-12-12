---
name: hyperloglog
description: Estimate how many DISTINCT items a huge stream contains using a few kilobytes (HyperLogLog, ~1.6% error at p=12), where duplicates never inflate the count and two sketches merge into the sketch of their union. Use this whenever Max needs a distinct count (unique users, symbols, events, IPs) over data too large to hold in a set, or wants to combine distinct counts across days/shards. Pairs with bloom-filter (membership) and reservoir-sample.
---

# hyperloglog

Counting distinct items exactly takes memory that grows with the count. HyperLogLog estimates it with a fixed handful of registers. It hashes each item and records, per register, the longest run of leading zeros it has seen. Long runs are rare, so they show that many distinct items have passed. Seeing an item twice changes nothing, and two sketches merge into the sketch of their union.

## The tool (ships with this skill)

`hll.py` - pure stdlib (sha256), selftest 6/6:

```
from hll import HyperLogLog
h = HyperLogLog(p=12)              # 4,096 registers, ~1.6% typical error
for x in stream: h.add(x)
h.count(); h.merge(other_day)      # union across days or shards
python hll.py --selftest           # 20,000 distinct -> 20,055 (0.27% off); duplicates don't move it
```

## Uses

Use it for unique counts over big streams or logs, distinct symbols or users per day, and merging daily sketches into a weekly unique count without double-counting overlap. Raise `p` for more accuracy at more memory: error is about 1.04/√(2^p). It estimates HOW MANY distinct items there are. To ask whether ONE particular item was seen, use `bloom-filter`.
