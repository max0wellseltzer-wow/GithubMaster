---
name: caricature
description: Exaggerates each item's distinguishing z-scores to name its signature features and measures how far the caricature pulls it from its nearest neighbour. Use this whenever Max compares a handful of strategies or skills and wants to know what makes each one itself. Pairs with per-capita, speciation and pov-core.
---

# caricature

A **distort** lens borrowed from cartoonists. Faces are recognised faster as caricatures, because the features that make a face different from the average are enlarged. This lens finds each item's signature, the z-scores that stick out, and enlarges only those. It then checks whether the caricature stands further from its closest look-alike.

## The tool (ships with this skill)

`caricature.py`: pure stdlib on top of pov-core. Selftest 6/6.

```
python caricature.py <items.json|table.csv> [--opt k=2] [--opt min_z=0.8] [--json]
python caricature.py --selftest
from caricature import apply
```

Example (pov-core probe items):

```
[caricature] (items) 5 items over 3 features; caricature x2 widens the nearest-neighbour gap 0.88x-2.07x; most generic carry
  - trend is itself because sharpe +1.1 sd, turnover -0.8 sd; nearest look-alike carry at 1.30 -> caricature x2 stands 2.37 from carry
```

The signature is the features with |z| >= `min_z`, or the single most extreme one. The output gives the nearest neighbour before and after, and a CLOSER flag when the caricature backfires because the look-alike shares the same signature, as carry and momentum both do through drawdown. It also names the most generic item (nearest the centroid) and groups of items with the same signature columns.

## Uses and limits

- z-scores over a handful of items are unstable. With 5 items, one entry moves every z.
- Euclidean distance on equally weighted features. A correlated feature pair counts double.
- Paper-only for strategy comparisons. For telling true groups apart, use speciation.
