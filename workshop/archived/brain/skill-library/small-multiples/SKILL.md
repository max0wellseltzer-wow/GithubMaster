---
name: small-multiples
description: Splits a series into many consecutive panels and measures how many panels agree with the whole-sample slope sign and mean sign. Use this whenever Max sees one result on the full sample and wants to know if it shows up in every slice. Pairs with granularity-switch, regime-split and pov-core.
---

# small-multiples

A **plural** lens in Tufte's sense. Instead of one big chart, it draws many small ones and counts how many tell the same story. A staircase can rise overall while every single step falls. One headline slope can be carried by two of eight panels.

## The tool (ships with this skill)

`small_multiples.py`: pure stdlib on top of pov-core. Selftest 7/7.

```
python small_multiples.py <series> [--opt panels=6] [--json]
python small_multiples.py --selftest
from small_multiples import apply, cut
```

Example (pov-core probe series):

```
[small-multiples] (series) whole-sample slope +0.3876/step; panel agreement 75%-100% (worst at 4 panels)
  - 3 panels: 100% agree with the whole slope sign, 100% with the mean-step sign; dissenting panels none
```

The lens splits the series into 3, 4, 6 and 8 panels, keeping splits with 3+ points per panel; `panels` forces one split. Per panel it fits a least-squares slope and takes the mean step. Dissenting panels are named by index range.

## Uses and limits

- Consecutive panels only. For regimes cut where the data shifts rather than at even intervals, use regime-split.
- A panel of 3 points has a fragile slope. Agreement at 8 panels on a short series means little.
- Paper-only.
