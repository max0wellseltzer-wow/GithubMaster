---
name: dutch-angle
description: Tilts inputs by a constant shift and a constant scale and checks which outputs respond in proportion, stay put or distort (summary stats of a series, a fitted input to output relation for items). Use this whenever Max wonders whether a metric is fair to compare across price levels, units or offsets. Pairs with metamorphic-test, unit-swap, symmetry-variants and pov-core.
---

# dutch-angle

A DISTORT lens of the point-of-view family (engine: pov-core). A Dutch angle tilts the camera, and anything that changes shape under the tilt was depending on the frame. The lens recomputes thirteen summary statistics of a series on x + shift and on x * scale, and classes each response as moves with it, invariant or DISTORTED (with the factor). Percent and ratio metrics such as pct return, Sharpe of steps, drawdown % and the coefficient of variation are the usual ones to distort under an offset. For items, it fits y = a + b*x, reports the elasticity, and lists the rows where a +shift tilt of x departs most from a proportional response.

## The tool (ships with this skill)

```
python dutch_angle.py --selftest
python dutch_angle.py <series|items.json> [--opt shift=50 --opt scale=2 --opt x=COL --opt y=COL] [--json]
```
```python
from dutch_angle import apply, stats
apply(closes)["stats"]["distorted"]          # which stats depend on the price level
apply(rows, x="size", y="cost")["stats"]     # elasticity, intercept, verdict
```
Example: `[dutch-angle] (series) 5 of 13 statistics distort under a constant tilt: pct return, mean pct step, sharpe of steps, max drawdown pct, coef of variation`

## Uses and limits

- The default shift is half the absolute mean of the series and the default scale is 2. Percent metrics are skipped when the series has any value <= 0.
- The lens tests sensitivity to the frame only. Which frame is correct is a modelling choice the lens does not make.
- Price series work is paper-only research.
