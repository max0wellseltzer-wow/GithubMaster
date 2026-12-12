---
name: add-a-dimension
description: Conditions every pairwise slope in a table on each extra attribute and reports Simpson reversals where the pooled sign disagrees with every within-group sign. Use this whenever Max has a pooled relationship and wants to know if a hidden third variable flips it. Pairs with flatland, regime-split and pov-core.
---

# add-a-dimension

A **scale** lens that adds a dimension, the opposite of flatland. A pooled pattern is seen from a vantage with one axis missing. This lens adds each other attribute as that axis and checks whether the pattern still points the same way inside every slice.

## The tool (ships with this skill)

`add_a_dimension.py`: pure stdlib on top of pov-core. Selftest 7/7.

```
python add_a_dimension.py <items.json|table.csv> [--opt x=col] [--opt y=col] [--json]
python add_a_dimension.py --selftest
from add_a_dimension import apply; apply(rows, x="treat", y="recovery")
```

Example (pov-core probe items):

```
[add-a-dimension] (items) 3 pair x attribute checks; 0 Simpson reversal(s), 1 split(s)
  - turnover on sharpe: pooled slope -1.24; adding drawdown -> drawdown<=0.25: -1.23, drawdown>0.25: +7 => splits
```

Text columns split by value. Numeric columns split at the median. Tags: SIMPSON REVERSAL (every group disagrees with the pooled sign), splits (groups disagree with each other), attenuates (same sign, under half the size), survives.

## Uses and limits

- Least-squares slopes on 2+ rows per group. With tiny groups one row decides a slope.
- It conditions on one attribute at a time and has no multivariate model. A reversal tells you to look closer; it does not identify the cause.
- Paper-only for strategy tables.
