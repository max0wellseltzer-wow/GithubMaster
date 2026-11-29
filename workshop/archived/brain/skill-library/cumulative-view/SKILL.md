---
name: cumulative-view
description: Runs a cumulative sum over a series' increments and finds the shortest window holding most of the net total, the peak before giveback and the flat stretches. Use this whenever Max sees a total and wants to know when it was actually earned. Pairs with marginal-view, drawdown-stats and pov-core.
---

# cumulative-view

A **time** lens that accumulates. A total hides when it was made. This lens shows it: often most of a year's P&L arrived in a few weeks, the running total peaked and gave some back, and long stretches added nothing.

## The tool (ships with this skill)

`cumulative_view.py`: pure stdlib on top of pov-core. Selftest 7/7.

```
python cumulative_view.py <series> [--opt share=0.8] [--opt mode=auto|levels|increments] [--json]
python cumulative_view.py --selftest
from cumulative_view import apply, shortest_window
```

Example (pov-core probe series):

```
[cumulative-view] (series) net +9.8; 80% of it arrived in 30% of the steps; giveback from peak 0.4
  - read as levels -> steps; net total +9.8 over 23 steps
```

It reports the shortest contiguous window that reaches `share` of the net total, the step where half the total was reached, the peak of the running total with the giveback after it, and the longest flat stretch (movement under 5% of the range). In auto mode, a positive series with high lag-1 autocorrelation or small steps is read as levels and differenced first.

## Uses and limits

- The shortest-window search is O(n^2) on prefix sums. That is fine up to a few thousand points.
- Auto mode can misread positive counts as levels. Force it with `--opt mode=increments`.
- Paper-only on P&L series. For drawdown depth and duration, use drawdown-stats.
