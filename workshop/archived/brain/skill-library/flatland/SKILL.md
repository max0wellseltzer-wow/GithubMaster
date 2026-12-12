---
name: flatland
description: Collapses a table along one dimension into group averages and compares each pair's correlation before and after, reporting ecological patterns that appear or vanish. Use this whenever Max sees a relationship in averaged or grouped numbers and wants to know if it holds row by row. Pairs with add-a-dimension, regime-split and pov-core.
---

# flatland

A **scale** lens that removes a dimension. It averages a table over one dimension, the way a flatlander sees a sphere as a circle, and checks which relationships survive the flattening. Group averages can show a strong pattern that no single row has (the ecological fallacy). They can also hide one that every row has.

## The tool (ships with this skill)

`flatland.py`: pure stdlib on top of pov-core. Selftest 7/7.

```
python flatland.py <items.json|table.csv> [--opt by=column] [--opt bins=3] [--json]
python flatland.py --selftest
from flatland import apply; apply(rows, by="sector")
```

Example (pov-core probe items):

```
[flatland] (items) 3 pair-collapses; 2 pattern(s) appear, vanish or flip when a dimension is flattened
  - sharpe vs turnover collapsing drawdown into 3 groups: rows r=-0.44, groups r=+0.04 -> VANISHES
```

The collapsed dimension is a text column, or each numeric column cut into quantile bins. Tags: FLIPS (sign reverses), VANISHES (|r| 0.3 or more by rows, under 0.3 by groups), APPEARS (under 0.3 by rows, 0.7 or more by groups), AMPLIFIES, holds.

## Uses and limits

- With 3 groups the group-level r rests on 3 points and is noisy. That noise is the warning: an average-level pattern built on so few points is weak evidence.
- Pearson only. Pair it with rank-lens if outliers matter.
- Paper-only where the rows are strategies or trades. It changes the view and makes no trading decision.
