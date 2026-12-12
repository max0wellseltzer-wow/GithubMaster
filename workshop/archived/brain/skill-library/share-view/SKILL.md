---
name: share-view
description: Converts each numeric column to percent of total and measures concentration with top share, Herfindahl index, effective count and Gini. Use this whenever Max wants to know whether a total is broad or carried by one or two items. Pairs with per-capita, keystone-find and pov-core.
---

# share-view

A **plural** lens. It shows a total as a crowd of contributors, then asks whether the crowd is real. Five strategies behave like 2.8 effective ones when one of them holds half the turnover.

## The tool (ships with this skill)

`share_view.py`: pure stdlib on top of pov-core. Selftest 6/6.

```
python share_view.py <items.json|table.csv|series> [--opt cover=0.8] [--json]
python share_view.py --selftest
from share_view import apply, concentration
```

Example (pov-core probe items):

```
[share-view] (items) most concentrated: turnover (2.8 effective of 5, top reversion 53%)
  - turnover: reversion holds 53%; HHI 0.356 = 2.8 effective of 5; Gini 0.45; 3 item(s) make 80%
```

Per column it reports the top item and its share, HHI = sum of squared shares, the effective count 1/HHI, the Gini coefficient and how many items make up `cover` of the total. Columns are sorted most concentrated first. Columns with negative values are skipped and listed.

## Uses and limits

- Shares only make sense for additive, non-negative quantities. A share of Sharpe is shown, but read it as a rough sketch.
- On a price series every point gets a near-equal share. That is correct and says nothing; use it on volumes or P&L contributions instead.
- Paper-only where the items are positions.
