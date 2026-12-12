---
name: projection-shift
description: Builds the same composite score of a set of items under z-score, min-max, rank and percent-of-max normalizations and measures the ranking distortion between them with Kendall tau and leader changes. Use this whenever Max combines several metrics into one score and wants to know if the normalization picked the winner. Pairs with rank-lens, per-capita, signal-fusion and pov-core.
---

# projection-shift

A **distort** lens. Like a map projection, a normalization is a choice that bends distances. To add Sharpe, turnover and drawdown into one score, each must first be put on a common scale. This lens builds the equal-weight composite under four scalings: z-score, min-max, rank and percent-of-max. Columns named like drawdown, turnover, cost, vol, risk, loss or fee count as lower-is-better. It reports each scaling's leader and order and the Kendall tau between every pair of orders.

## The tool (ships with this skill)

`projection_shift.py`: pure stdlib on top of pov-core. Selftest 6/6.

```
python projection_shift.py <items.json|table.csv> [--opt lower=drawdown;turnover] [--json]
python projection_shift.py --selftest
from projection_shift import apply; apply(rows, lower="cost;dd")
```

Example (pov-core probe items):

```
[projection-shift] (items) 1 distinct leader(s) across 4 projections; worst pair z-score vs pct-of-max tau +0.80; lower-is-better: drawdown, turnover
  - z-score    leader trend; order trend > pm-calibration > carry > momentum > reversion
```

## Uses and limits

- Equal weights only. For weight sensitivity use funhouse-mirror.
- Percent-of-max is offset-sensitive: a column like a price level near 100 barely moves under it. That is the distortion the lens is built to show.
- With 3 items tau has few values, so read the leader changes. Paper-only for strategy tables.
