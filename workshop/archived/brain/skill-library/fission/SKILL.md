---
name: fission
description: Split one workload into two balanced, independently-viable halves (greedy load balancing), and say honestly when something cannot be split into two viable parts. Use this whenever Max wants to partition work/data/items into two roughly equal groups, parallelize a job across two workers, divide a batch in half by load (not just by count), or asks to "split this evenly / in two". A reproduction-family skill (binary fission); pairs with fission's cousins polyploid and broadcast-spawn.
---

# fission

A cell divides into two complete, roughly equal daughter cells. A good 2-way split of work is the same idea: balance by LOAD, not by count (two groups of equal size can still be wildly unequal in work), and keep each half viable. And a single indivisible item cannot become two viable cells - the tool reports that instead of handing back an empty half.

## The tool (ships with this skill)

`fission.py` - pure stdlib, deterministic, selftest 6/6:

```
from fission import fission
r = fission([3, 1, 1, 2, 2])     # -> {a, b, sum_a, sum_b, imbalance, both_viable}
python fission.py --selftest
```

- Input is a list of weights (work estimates); output is two index-bins with near-equal total weight (longest-processing-time greedy), the imbalance, and `both_viable`.
- `both_viable=False` means the input could not form two non-empty halves - a real answer, not a crash.

## When to use it

Balancing a batch across two runners, splitting a test suite into two shards of equal duration, or any divide-in-two where the pieces differ in size. For N-way redundancy or voting rather than a 2-way split, see polyploid and quorum-sense; to split *one capability* off a parent (not partition a set), see bud.
