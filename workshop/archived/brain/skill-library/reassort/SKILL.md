---
name: reassort
description: Generate every combination of two variants by swapping whole interchangeable modules/segments, and pick the best under a score - principled A/B/.../N composition over parts. Use this whenever Max has two implementations that share the same component slots and wants to mix-and-match them, find the best combination of modules from two versions, A/B whole components (not just params), or asks "what if we take the X from version 1 and the Y from version 2?". A reproduction-family skill (viral reassortment); pairs with signal-fusion and cross-breed.
---

# reassort

Pandemic flu arises when two strains co-infect a cell and swap whole genome segments - not point mutations, entire interchangeable modules. When you have two versions of a system that share the same component slots (two data loaders, two scorers, two renderers), the best system is often a reassortant: this loader, that scorer. This generates every such combination and, with a score, finds the winning recipe - and tells you which parent each segment came from.

## The tool (ships with this skill)

`reassort.py` - pure stdlib, deterministic, selftest 6/6:

```
from reassort import reassortants, best_reassortant
kids = reassortants(strain_A, strain_B, segments=["loader", "scorer"])   # 2^k children, each with _origin
best = best_reassortant(strain_A, strain_B, segments, score=my_score)
python reassort.py --selftest
```

- Each parent is a dict keyed by the same segment names; each child picks each segment from A or B.
- Every child carries an `_origin` tuple (which parent gave each segment) so the winning recipe is legible.

## Use it, and mind the count

This is the right tool when components are genuinely interchangeable and you want the best mixture, not just the better whole. The combination count is 2^k in the number of segments, so it is for a handful of segments, not dozens - and when the `score` is a statistical measure, remember you are testing many combinations, so deflate for the count (see signal-nulls) before believing the winner. For fusing two signals into one stream (rather than swapping modules), use signal-fusion.
