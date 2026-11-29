---
name: rank-lens
description: Replaces values by ranks and checks whether each conclusion (trend sign, pairwise correlation sign and strength) survives without the raw magnitudes. Use this whenever Max suspects one outlier is carrying a conclusion. Pairs with rank-stats, bootstrap-ci and pov-core.
---

# rank-lens

An **obliterate** lens. It erases the magnitudes and keeps only the order. If a conclusion survives on ranks, it does not depend on one huge value. If it dies, the lens names the point whose removal moves the raw result most.

## The tool (ships with this skill)

`rank_lens.py`: pure stdlib on top of pov-core. Selftest 6/6.

```
python rank_lens.py <series|items.json> [--json]
python rank_lens.py --selftest
from rank_lens import apply, grade
```

Example (pov-core probe series):

```
[rank-lens] (series) 1 of 1 conclusion(s) survive the switch to ranks; 0 flip
  - trend over time: raw r +0.76 (strong), rank r +0.76 (strong) -> SURVIVES; dropping point 23 moves raw r to +0.72
```

A conclusion is a sign plus a strength class: weak below 0.3, moderate below 0.7, strong above. It is checked with Pearson on raw values and Spearman on ranks. Grades: SURVIVES, WEAKENS, STRENGTHENS, FLIPS. A series is judged on its trend over time; items are judged on every numeric pair.

## Uses and limits

- Two summary numbers per conclusion. It does not test significance; use bootstrap-ci or rank-stats for that.
- The lever point is found by leave-one-out on Pearson, so it names one outlier, not a cluster.
- Paper-only where the subject is returns.
