---
name: kalman-filter
description: Estimate a hidden value (or a level plus trend) from noisy measurements with a Kalman filter - an optimal running estimate that blends each new reading by how uncertain you are vs how noisy the reading is, and reports its own variance. Use this whenever Max wants to smooth a noisy series without the lag of a moving average, track a drifting or trending quantity (a price level, a sensor, a fair value), fuse noisy readings over time, or asks "what's the true value under this noise?". Pairs with homeostasis and half-life.
---

# kalman-filter

A moving average smooths noise but lags by its window, and you have to pick the window. A Kalman filter keeps a best estimate and its uncertainty, and blends each new measurement in by the Kalman gain: when the estimate is shaky, it trusts the new reading more, and when the reading is noisy, it trusts the estimate more. Two knobs (process noise `q`, measurement noise `r`) set the trade-off, and it tells you how confident it is at every step.

## The tool (ships with this skill)

`kalman.py` - pure stdlib, selftest 7/7:

```
from kalman import local_level, local_trend
local_level(zs, q=1e-3, r=1.0)                     # -> {estimates, variances, gains}
local_trend(zs, q_level=1e-3, q_slope=1e-5, r=1.0) # -> {levels, slopes}  (tracks a moving target)
python kalman.py --selftest
```

- **local_level**: the hidden value drifts as a random walk. Use it for a noisy level.
- **local_trend**: level plus slope. Use it for something trending (it doesn't lag a ramp the way the level model does).
- Bigger `q` means it follows changes faster but smooths less. Bigger `r` means it trusts measurements less.
- The selftest checks that the filter beats raw readings on error, converges, shrinks its variance, recovers a slope of 0.5, and reduces to the running mean when there's no process noise. That last check caught a numerical-precision bug, which is now fixed.

## Uses

Use it for a de-noised price or level without moving-average lag, a trend estimate with error bars, smoothing sensor or metric streams, or as the "true value" input to a controller (`homeostasis`). Tune `r` from the measurement noise you actually see, and `q` from how fast the truth really moves.
