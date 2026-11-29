---
name: spotlight
description: Rank items by one attribute, show the lit top-k and measure how much of the total mass is left in the dark below. Use this whenever Max ranks strategies or skills by one number and wants to know what the top list hides. Pairs with rank-stats, blind-spot-sweep and keystone-find.
---

# spotlight

A FOCUS lens of the point-of-view family (engine: pov-core). A top-k list lights a few items and leaves the rest dark. This lens measures the dark: the share of the attribute's total held by the unlit items, and which unlit items hold the maximum or minimum of any other numeric attribute. That shows what a ranking on one number throws away.

## The tool (ships with this skill)

```
python spotlight.py --selftest
python spotlight.py <items.json|table.csv> [--opt attr=sharpe --opt k=2] [--json]
```
```python
from spotlight import apply
v = apply(rows, attr="sharpe", k=2); v["stats"]["dark_mass"], v["stats"]["hidden"]
```
Example: `[spotlight] (items) spotlight on sharpe top 2: 39% of the mass and 2 other-attribute extremes sit in the dark`

## Uses and limits

- Mass is the sum of absolute values. That makes sense for sizes and counts. For signed scores like Sharpe it only roughly stands for importance.
- The tool reports both the max and the min of each other attribute because it cannot know which direction is good. Read 'min drawdown' as good and 'max turnover' as costly yourself.
- Strategy rankings: paper-only.
