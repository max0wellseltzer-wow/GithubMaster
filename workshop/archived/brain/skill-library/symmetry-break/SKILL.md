---
name: symmetry-break
description: Pick exactly one option from a perfect tie - deterministically (reproducible for a given seed), order-independently, and unbiasedly across seeds - using a stable hash. Use this whenever Max must resolve a tie, elect a leader among equals, choose one of several equally-good candidates, or needs a "random but fixed and fair" selection that two machines will agree on. Pairs with quorum-sense and stigmergy.
---

# symmetry-break

A pencil balanced on its tip is symmetric in every direction yet must fall ONE way - a definite outcome emerges from a situation with no preferred direction. Ties need the same resolution, and the naive fixes are both bad: "pick the first" is biased toward input order, "pick at random" can't be reproduced or agreed on by two machines. A stable hash breaks the tie definitely, reproducibly, order-independently, and without a permanent favorite.

## The tool (ships with this skill)

`symmetry_break.py` - pure stdlib, deterministic, selftest 6/6:

```
from symmetry_break import break_tie
break_tie(options, seed=0, key=None)   # one option; fixed for a seed, unbiased across seeds
python symmetry_break.py --selftest
```

- Fixed for a given `(options, seed)`, independent of option order, and spreads unbiasedly over options as the seed varies (so rotating the seed rotates the winner fairly).
- `key` maps a structured option to a hashable identity (e.g. a record's id).

## Where it's useful

Deterministic leader election (every node computes the same winner from the same seed), reproducible tie-breaking in a ranking, choosing a shard/replica for a key, or any "fair, fixed, agreed" pick. Vary the seed (e.g. per epoch) to rotate the choice without bias. For deciding whether to ACT at all based on agreement among voters use `quorum-sense`; `symmetry-break` is specifically for choosing ONE among equals once you've decided to pick.
