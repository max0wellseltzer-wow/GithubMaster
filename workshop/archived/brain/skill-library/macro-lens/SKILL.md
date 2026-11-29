---
name: macro-lens
description: Profile one item on every numeric attribute as a percentile of the population, flag where it is extreme and score how typical it is overall. Use this whenever Max zooms in on one strategy or skill and asks how it really compares on everything, not just the headline number. Pairs with spotlight, rank-stats and outside-view.
---

# macro-lens

A FOCUS lens of the point-of-view family (engine: pov-core). A ranking puts one number on every item. A macro lens fills the frame with one item and shows all of its attributes at once. Each attribute becomes a midrank percentile within the population. Attributes in the top or bottom `edge` are flagged, and an atypicality score (0 = median everywhere, 1 = extreme everywhere) says how far the item sits from the crowd. With no item named, the lens picks the most atypical one.

## The tool (ships with this skill)

```
python macro_lens.py --selftest
python macro_lens.py <items.json|table.csv> [--opt item=trend --opt edge=0.2] [--json]
```
```python
from macro_lens import apply
v = apply(rows, item="trend"); v["stats"]["percentiles"], v["stats"]["extremes"], v["stats"]["atypicality"]
```
Example: `[macro-lens] (items) macro on trend: atypicality 0.67 (rank 1 of 5), extremes: top sharpe, bottom turnover`

## Uses and limits

- Percentiles only show order. They cannot say which direction is good, so "bottom turnover" may be a strength. Read the direction yourself.
- With few items the percentiles are coarse: five items give only 10/30/50/70/90.
- Only columns that are numeric in every row are profiled.
- Strategy comparisons: paper-only.
