---
name: rear-view-mirror
description: Judges a series from only its last N events at several N and compares each verdict (direction, win rate, volatility) with the full-history verdict, naming the N where they flip. Use this whenever Max reacts to the last few results and wants to know if the whole record agrees. Pairs with regime-split, hysteresis, cumulative-view and pov-core.
---

# rear-view-mirror

A TIME lens of the point-of-view family (engine: pov-core). It shows what you would conclude if the last few events were all you could see. For each window N on a Fibonacci ladder (3, 5, 8, 13, 21 ...), the verdict is direction, win rate and volatility, compared with the full-history verdict. A flip is a different direction, a win rate on the other side of 50%, or a volatility ratio outside 0.67 to 1.5. The view names the windows that mislead and the shortest N from which every longer window agrees.

## The tool (ships with this skill)

```
python rear_view_mirror.py --selftest
python rear_view_mirror.py <file|series> [--json] [--opt n=5] [--opt on=levels|changes]
```
```python
from rear_view_mirror import apply
apply(trade_pnls, on="values")["stats"]["flips"]     # e.g. [3, 5]
```
Example: `last   3: down mean -0.933, win 0%, vol x0.62 -> FLIPS: direction down vs up; win rate 0% vs 90%; volatility x0.62`

## Uses and limits

- A flip shows that the recent window and the full record disagree. It does not say which one is right: the recent window may be a real regime change (see regime-split, changepoint).
- Level series (all positive, wandering) are read on their changes. Force the reading with `on=`.
- Paper-only: a view of past results, not a trading signal.
