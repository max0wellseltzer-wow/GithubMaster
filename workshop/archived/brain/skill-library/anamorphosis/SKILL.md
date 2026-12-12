---
name: anamorphosis
description: Reweights the averages of a set of items by a chosen weight column and reports how far each weighted mean moves from the equal-weight mean and which item captures the weight. Use this whenever Max reads an equal-weight average and wants to see the picture under capital, volume or importance weights. Pairs with cartogram, per-capita, share-view and pov-core.
---

# anamorphosis

A **distort** lens. An anamorphic image only looks right from one angle, and an average only looks right under one weighting. This lens takes every numeric column as a weight (or the one you name) and recomputes every other column's mean under it. For each pair it gives the shift from the equal-weight mean in standard deviations, plus the DRIVER: the item whose excess weight times its deviation moves the mean most.

## The tool (ships with this skill)

`anamorphosis.py`: pure stdlib on top of pov-core. Selftest 6/6.

```
python anamorphosis.py <items.json|table.csv> [--opt weight=turnover] [--opt metric=sharpe] [--json]
python anamorphosis.py --selftest
from anamorphosis import apply; apply(rows, weight="cap")
```

Example (pov-core probe items):

```
[anamorphosis] (items) 6 reweightings; biggest bend sharpe by turnover -0.34 sd, driven by reversion
  - sharpe weighted by turnover: 0.66 equal -> 0.5207 weighted (-0.35 sd); driver reversion holds 53% of the turnover weight vs 20% equal
```

## Uses and limits

- A weight column must be non-negative and not all zero. Columns that fail are skipped.
- Sweeping every column as a weight is exploratory. Meaningful weights are capital, volume, trade count or time; a Sharpe-weighted drawdown is a curiosity.
- It shows how the mean moves, not whether the move is significant. Paper-only for strategy tables.
