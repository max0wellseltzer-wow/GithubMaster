---
name: veil-of-ignorance
description: Scores each option without knowing which position you will hold (columns normalised, costs flipped) and reports the maximin and the mean choice and where they disagree. Use this whenever Max must pick among options that land differently on different people, lanes or metrics. Pairs with cost-to-whom, risk-parity, negotiation-table and pov-core.
---

# veil-of-ignorance

A VALUE lens of the point-of-view family (engine: pov-core). You choose before you learn which seat you will sit in. Rows are options and each numeric column is a position (a party, a lane, a metric). Columns are scaled to 0..1 and cost-like columns are flipped. Each option is then scored by its worst position (maximin, Rawls) and its average position (equal odds, Harsanyi). The lens reports both winners, whether they disagree, and the position that would hurt you most under each option.

## The tool (ships with this skill)

```
python veil_of_ignorance.py --selftest
python veil_of_ignorance.py <file.json|csv> [--json] [--opt costs=drawdown,turnover] [--opt raw=1]
```
```python
from veil_of_ignorance import apply
apply([{"name": "boom", "a": 10, "b": 10, "c": 0}, {"name": "even", "a": 6, "b": 6, "c": 6}], raw=1)
```
Example: `the veil splits: equal odds pick boom but the worst-off position prefers even (mean gives up 0.67, floor rises 6.00)`

## Uses and limits

- Min-max scaling makes positions comparable only in rank-like terms, and one outlier stretches a column. Use `raw=1` when the columns are already payoffs in the same unit.
- Cost columns are detected by name. Override with `costs=`.
- Paper-only for strategy tables: it ranks options and executes nothing.
