---
name: marginal-view
description: Switches a series from levels to step differences and lists where the two stories disagree on direction, the biggest event and persistence. Use this whenever Max reads a level chart and wants to know what the changes themselves say. Pairs with cumulative-view, log-lens and pov-core.
---

# marginal-view

A **focus** lens that moves from stock to flow. A level chart and a chart of its changes can tell different stories. The level can be up while most steps are down. The level's peak can be far from the biggest event. A level can look persistent while the steps have no memory at all.

## The tool (ships with this skill)

`marginal_view.py`: pure stdlib on top of pov-core. Selftest 7/7.

```
python marginal_view.py <series file|numbers> [--json]
python marginal_view.py --selftest
from marginal_view import apply; apply([10, 9.9, 9.8, 15, 14.9])
```

Example (pov-core probe series):

```
[marginal-view] (series) levels and changes disagree on 2 of 4 counts: concentration, persistence
  - levels say: up +9.8 (100 -> 109.8), peak at 22, trough at 9, lag-1 autocorr +0.86
```

There are four clash checks. Direction: the net sign against the median step and the share of up steps. Event: the biggest step is more than 1 step from the level's peak or trough. Concentration: one step is 50% or more of the net. Persistence: level autocorrelation above 0.8 while step autocorrelation stays under 0.2 in size.

## Uses and limits

- It reads one series with simple differences. It does not detrend or adjust for seasonality.
- The persistence clash is a hint of a random walk, not a test. Use hurst or adf-test for that.
- Paper-only on price series.
