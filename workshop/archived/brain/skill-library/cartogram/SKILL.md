---
name: cartogram
description: Redraws a set of items with area set by an importance weight instead of one-per-item count and reports the total-variation gap, the most inflated and shrunken items and a text bar map. Use this whenever Max counts items as equals and wants to see the map sized by what each one actually weighs. Pairs with anamorphosis, share-view, keystone-find and pov-core.
---

# cartogram

A **scale** lens. On a count map, every row is one unit of area. A cartogram gives each region the area of its weight instead, such as capital, volume, trades or users. If the rows carry a repeated text column (sector, venue, lane), the regions are those groups; otherwise each item is a region. For each weight the lens reports the total-variation gap between the two maps and the most swollen and shrunken regions, and it draws a text bar map for the most distorting weight.

## The tool (ships with this skill)

`cartogram.py`: pure stdlib on top of pov-core. Selftest 7/7. A `.csv` path is always read as table rows (each row an item), so a two-column `name,weight` CSV works too.

```
python cartogram.py <items.json|table.csv> [--opt weight=turnover] [--opt group=sector] [--json]
python cartogram.py --selftest
from cartogram import apply; apply(rows, weight="cap", group="sector")
```

Example (pov-core probe items):

```
[cartogram] (items) 5 regions; most distorting weight turnover (gap 0.34), reversion swells most
  - sized by turnover: map gap 0.34 (total variation); reversion swells 20% -> 53%, trend shrinks 20% -> 3%
```

## Uses and limits

- The gap is 0 when weight follows count and approaches 1 when one tiny region holds all the weight.
- Group detection takes the first text column with repeated values. Pass group= when a table has several.
- It compares shares, not levels. For concentration indexes (HHI, Gini) use share-view, and for reweighted means use anamorphosis.
