---
name: last-one-standing
description: Eliminates items one round at a time by their weakest standardized criterion and reports the survival order and the criterion that knocked out each one. Use this whenever Max ranks strategies on several metrics and wants the one with no fatal weakness. Pairs with rank-lens, spotlight, projection-shift and pov-core.
---

# last-one-standing

An OBLITERATE lens of the point-of-view family (engine: pov-core). Each round the survivors are re-standardized and the item whose worst criterion is the worst of all is knocked out. The lens reports what killed it. The last item standing is the one with no fatal weakness. The lens also names the plain mean-z leader, so you can see when an average hides one bad number.

## The tool (ships with this skill)

```
python last_one_standing.py --selftest
python last_one_standing.py <items.json|table.csv> [--opt minimize=drawdown,turnover] [--json]
```
```python
from last_one_standing import apply
v = apply(rows); v["stats"]["winner"], v["stats"]["mean_winner"], v["stats"]["survival_order"]
```
Lower is better for criteria named like drawdown, turnover, cost, fee, vol, risk, loss, lag, error or latency, or for any you pass with `minimize=`.

Example: `[last-one-standing] (items) trend survives 4 elimination rounds on 3 criteria (mean-z leader trend)`

## Uses and limits

- Every criterion has equal standing. A criterion you do not care about can still knock out an item.
- z-scores on very few survivors are coarse. In the last rounds, one item's number decides.
- Strategy rankings are paper-only.
