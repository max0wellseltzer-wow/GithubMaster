---
name: long-exposure
description: Accumulate a series or each column's rank over the whole window to show where it dwelt, how far its trail ran and how much of that path was net travel. Use this whenever Max looks at a snapshot ranking or level and asks where things have actually been. Pairs with time-lapse, rear-view-mirror and cumulative-view.
---

# long-exposure

A TIME lens of the point-of-view family (engine: pov-core). A snapshot shows where a thing is. A long exposure leaves the shutter open and shows where it has been. For a series, the lens builds a dwell map over the level range: the share of bars spent in each band and the number of separate visits, plus the bands it crossed without stopping. It also measures the trail length (the sum of |steps|), the net travel, and their ratio, the efficiency (1 = a straight streak, near 0 = a scribble). For a table whose numeric columns are entities and whose rows are time, it does the same with each entity's rank.

## The tool (ships with this skill)

```
python long_exposure.py --selftest
python long_exposure.py <series.csv|table.csv> [--opt bins=8] [--json]
```
```python
from long_exposure import apply
v = apply(closes); v["stats"]["efficiency"], v["stats"]["dwell"]
v = apply(rows, kind="table"); v["stats"]["trails"]["BTC"]["path"]
```
Example: `[long-exposure] (series) trail 31 long for net travel +9.8 (efficiency 0.32); brightest band 3 holds 21% of the exposure`

## Uses and limits

- Bands are equal-width over the observed range. One spike stretches the range and thins the other bands; use hdr-view first if that happens.
- In table mode, rank 1 means the highest value in that row. That only makes sense when the columns are comparable (returns, scores), not raw prices in different units.
- Efficiency is a path statistic, not a forecast. Trend findings: paper-only.
