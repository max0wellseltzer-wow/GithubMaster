---
name: per-capita
description: Divides each numeric column of a set of items by every other column as a denominator and reports how the ranking and the leader change. Use this whenever Max compares raw totals and wants the per-unit view such as return per unit of drawdown. Pairs with share-view, rank-lens and pov-core.
---

# per-capita

A **value** lens that changes the yardstick. Raw totals favour whatever is biggest. Dividing by a denominator (people, capital, drawdown, turnover, hours) asks who is best per unit. This lens tries every denominator and shows how far the ranking moves.

## The tool (ships with this skill)

`per_capita.py`: pure stdlib on top of pov-core. Selftest 6/6.

```
python per_capita.py <items.json|table.csv> [--opt value=sharpe] [--opt denom=drawdown] [--json]
python per_capita.py --selftest
from per_capita import apply; apply(rows, value="gdp", denom="pop")
```

Example (pov-core probe items):

```
[per-capita] (items) 6 value/denominator views; leader changes in 4; lowest rank agreement -0.10 (drawdown per sharpe)
  - drawdown per sharpe: leader momentum -> reversion; rank agreement -0.10; biggest mover pm-calibration #5 -> #2
```

Rank agreement is Spearman between the raw and per-unit rankings, where -1 means fully reversed. The output also names the leader change and the biggest mover. A denominator with a zero or with mixed signs is skipped and listed under `skipped`.

## Uses and limits

- Rank 1 is the largest value. For costs, where smaller is better, read the ranking upside down.
- A ratio of two noisy numbers is noisier than either. A small denominator can make an item lead by accident; check it with boundary-view.
- Paper-only for strategy tables.
