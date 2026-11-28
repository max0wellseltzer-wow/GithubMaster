---
name: zoom-ladder
description: View one series at power-of-two resolutions and list which features (extremes, reversals, trend sign, drawdown) appear or vanish at each level. Use this whenever Max asks whether a pattern is real at every scale or only at one bar size. Pairs with hurst, telescope and changepoint.
---

# zoom-ladder

A SCALE lens of the point-of-view family (engine: pov-core). The same series is block-averaged at x1, x2, x4 ... (until fewer than 4 points remain). At each rung it computes a feature set: trend sign, reversals, choppy, drawdown at or above a threshold, a one-bar spike (move > 4 x median move), and which quarter holds the high and the low. It reports what vanishes and appears from rung to rung, what holds at every scale, and what is seen raw but gone at the coarsest rung.

## The tool (ships with this skill)

```
python zoom_ladder.py --selftest
python zoom_ladder.py <file|series> [--opt dd=0.05] [--json]
```
```python
from zoom_ladder import apply
v = apply([100, 101.2, ...]); v["stats"]["every"], v["stats"]["raw_only"]
```
Example: `[zoom-ladder] (series) 3 levels; holds at every scale: ... trend up; seen raw but gone at x4: drawdown >= 5%, spike`

## Uses and limits

- Block averages, not OHLC resampling. Highs and lows shrink as blocks grow, so a drawdown fades by construction. That fading is part of what the lens shows.
- The feature set is fixed and small. A pattern outside it is invisible here.
- Trading series: paper-only research.
