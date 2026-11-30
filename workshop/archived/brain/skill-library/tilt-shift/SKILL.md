---
name: tilt-shift
description: Keep the middle of a series sharp, blur or trim both ends, and test whether the slope and mean conclusion depends on the endpoints. Use this whenever Max sees a trend or return claim that might be made by the first or last few bars. Pairs with walk-forward-split, bootstrap-ci and squint.
---

# tilt-shift

A DISTORT lens of the point-of-view family (engine: pov-core). Tilt-shift photography keeps a band sharp and blurs the edges. Here the band is the middle of a series and the edges are the first and last `trim` share of bars. It fits an OLS slope and mean step on five views: full, middle only, no head, no tail, and ends blurred (each end replaced by its mean). It flags ENDPOINT-DEPENDENT when any view flips the slope sign or moves it by more than half. It also reports the share of the net move the two ends carry.

## The tool (ships with this skill)

```
python tilt_shift.py --selftest
python tilt_shift.py <file|series> [--opt trim=0.15] [--json]
```
```python
from tilt_shift import apply
v = apply(equity_curve); v["stats"]["flips"], v["stats"]["end_share"]
```
Example: `[tilt-shift] (series) ENDPOINT-DEPENDENT: trimming 3 bars per end moves the slope in middle only, ends blurred`

## Uses and limits

- OLS slope is sensitive to outliers inside the middle too. This lens only tests the ends.
- The 50% threshold is a fixed rule of thumb, with no p-value. Use bootstrap-ci for uncertainty.
- Trading series and equity curves: paper-only research.
