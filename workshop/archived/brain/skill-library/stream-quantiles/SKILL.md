---
name: stream-quantiles
description: Estimate running quantiles (median, p90, p99, any q) over a stream without storing it - the P-squared algorithm for one quantile in 15 numbers of memory, plus a mergeable bounded histogram that answers every quantile at once and combines shards. Use this whenever Max wants a running/streaming/rolling median or percentile, p95/p99 latency, tail slippage or tail loss over a feed too long or too live to sort, "what's the 90th percentile of X so far", percentiles from a file too big for this 3.9 GB PC, per-worker or per-day percentile summaries merged into one, or asks how much memory a quantile estimate costs. Pairs with welford-stats, reservoir-sample, and hyperloglog.
---

# stream-quantiles

A mean and stdev are cheap to keep running (welford-stats), but a median or p99 seems to need every value sorted. It does not: P-squared tracks a single quantile with five moving markers, and a bounded histogram of at most B centroids answers any quantile and can be merged across shards. Memory stays fixed however long the stream runs, and the tool reports exactly how many numbers it holds.

## The tool (ships with this skill)

`stream_quantiles.py` - pure stdlib, selftest 8/8:

```
from stream_quantiles import P2Quantile, StreamHistogram
p = P2Quantile(0.99).extend(xs); p.value(), p.memory()        # memory() == 15
h = StreamHistogram(100).extend(xs); h.quantiles([0.5, 0.9, 0.99]); h.merge(other_shard)
python stream_quantiles.py --q 0.5,0.9,0.99 < numbers.txt
python stream_quantiles.py --selftest   # P2 median on 20000 N(0,1) off statistics.median by 0.0020, in 15 numbers
```

- `P2Quantile(q)`: one quantile, O(1) memory and time per value; exact while fewer than 5 values have arrived.
- `StreamHistogram(max_bins)`: at most `max_bins` (centroid, count) pairs; min and max are exact; `merge()` combines summaries from different files or workers.
- Both reject NaN/inf values, q outside [0, 1], and quantiles of an empty stream.

## Uses and limits

Use it for live latency/slippage percentiles, tail-loss watches, and percentiles over files you cannot load whole. These are estimates, not exact order statistics: error is small in the body (0.002 sigma at the median on 20000 values) and larger in the far tail or on very lumpy or multimodal data. P-squared cannot be merged and cannot be asked for a different q later; use the histogram for that. Unlike reservoir-sample, which keeps a uniform random sample (great for re-analysis, noisy in the tails), these keep a deterministic summary aimed at quantiles.
