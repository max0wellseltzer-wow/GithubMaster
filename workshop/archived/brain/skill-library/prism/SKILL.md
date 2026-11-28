---
name: prism
description: Splits one aggregate number into its component contributions (shares, cumulative share, effective count of contributors, up and down gross for a series). Use this whenever Max sees a total or net move and asks where it actually came from. Pairs with shapley-potluck, reverse-telescope, cartogram and pov-core.
---

# prism

A FOCUS lens of the point-of-view family (engine: pov-core). One total hides its parts, the way white light hides its colours. Prism splits the total into each part's contribution, ordered by size. It reports each part's share of the gross, how many parts make 80% of it, the effective number of contributors (1 / sum of squared shares), and the parts that pull against the total. For a series, the net move is split by segment, and the gross up and gross down legs show how much travel the net move hides.

## The tool (ships with this skill)

```
python prism.py --selftest
python prism.py <items.json|table.csv|series> [--opt col=pnl --opt weight=size --opt segments=4] [--json]
```
```python
from prism import apply
apply(rows, col="pnl")["stats"]   # total, gross, parts_for_80pct, effective_parts, against, top
```
Example: `[prism] (items) total sharpe +3.3 splits into 5 parts; 3 make 80% of the gross, effective contributors 3.85`

## Uses and limits

- Only additive totals can be split this way (sums, or weight*value sums). Ratios such as a portfolio Sharpe do not add, so use shapley-potluck for those.
- Shares are of the gross (sum of absolute values), so offsetting parts show up instead of cancelling out.
- Trading P&L splits are paper-only research.
