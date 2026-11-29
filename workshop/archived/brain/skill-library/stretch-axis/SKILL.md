---
name: stretch-axis
description: Redraws a series under a tight, a zero-based and a padded y-axis and measures how the visual slope angle and the drawdown height change. Use this whenever Max reacts to a chart's steepness and wants to know how much of it is the axis range. Pairs with log-lens, fisheye, squint and pov-core.
---

# stretch-axis

A **distort** lens on the chart frame. The same numbers look like a cliff on a tight axis and a flat line on a zero-based one. This lens draws the series in a square chart under three y-ranges (tight min-max, zero-based, padded to 3x the range) and turns the visual impression into numbers: the trend's slope angle in degrees, the max drawdown as a share of chart height, and the typical bar move as a share of height.

## The tool (ships with this skill)

`stretch_axis.py`: pure stdlib on top of pov-core. Selftest 6/6.

```
python stretch_axis.py <series.csv|numbers> [--json]
python stretch_axis.py --selftest
from stretch_axis import apply; apply(series)
```

Example (pov-core probe series):

```
[stretch-axis] (series) the tight axis looks 7.6x steeper than the zero axis; drawdown height ranges 7%-59%
  - tight axis [97.5, 110.2]: trend climbs +35.1 deg, max drawdown fills 59% of the height, a typical bar moves 10.6%
```

## Uses and limits

- The chart is assumed square (width = height). A wide chart flattens every angle; the ratio between axes is what carries over.
- The slope is a least-squares line, so a V-shaped series can show a small angle while each leg is steep.
- It describes perception, not significance. Pair with log-lens for percent-vs-level questions. Paper-only for prices.
