---
name: reservoir-sample
description: Draw a fair random sample of k items from a stream of unknown or huge length in one pass and O(k) memory (Algorithm R), or a weighted sample proportional to item weights (A-Res), seeded for reproducibility. Use this whenever Max needs a representative random subset of data too big to load, a spot-check sample from a log/stream, random audit picks, or a weighted random draw. Pairs with bloom-filter and broadcast-spawn.
---

# reservoir-sample

You want 100 random items from a stream, but you don't know how long it is and can't hold it all. Reservoir sampling keeps exactly k items as the stream passes, and every item has the same k/n chance of being in the final sample, so it's genuinely uniform. The weighted variant picks items in proportion to a weight you give them.

## The tool (ships with this skill)

`reservoir.py` - pure stdlib, selftest 6/6:

```
from reservoir import sample, weighted_sample
sample(stream, k=100, seed=0)                         # uniform, one pass
weighted_sample(((item, w) for ...), k=10, seed=0)    # probability ~ weight
python reservoir.py --selftest   # each of 20 items lands ~25% of runs; weight 9 picked ~69%
```

## Uses

Use it for a random subset of a huge file or stream, unbiased spot-check rows from a log, random audit picks, or sampling rows for a quick test of a big dataset before running the full job. It's seeded, so pass the same seed to reproduce a sample exactly. Don't take "the first k items" as a sample: that's biased toward the beginning of the stream.
