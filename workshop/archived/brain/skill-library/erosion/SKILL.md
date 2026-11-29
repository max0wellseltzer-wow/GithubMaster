---
name: erosion
description: Detect a slow monotone drift buried in noise - a metric creeping up or down a little each step, not in one visible jump - with the nonparametric Mann-Kendall trend test. Use this whenever Max suspects something is gradually degrading or improving over time (latency creeping up, an edge decaying, quality slipping), wants a robust trend test that ignores outliers and distribution, or asks "is this slowly drifting, or just noisy?". Pairs with changepoint (a jump) and half-life (decay).
---

# erosion

A cliff isn't destroyed in one event - it's worn down by countless small forces whose direction is consistent even though any single step vanishes into noise. Metrics erode the same way, and the danger is that no single reading looks alarming. The Mann-Kendall test is built for exactly this: it throws away magnitude and asks only whether the direction of change is consistent beyond chance - robust to outliers and to whatever distribution the data has.

## The tool (ships with this skill)

`erosion.py` - pure stdlib, nonparametric, deterministic, selftest 6/6:

```
from erosion import mann_kendall
r = mann_kendall(series)   # -> {trend: increasing|decreasing|no trend, S, tau, Z, significant, n}
python erosion.py --selftest
```

- **tau** (−1..1) is the strength/direction; **significant** is True when |Z| > 1.96 (~p<0.05).
- It detects a slow drift even when the per-step change is smaller than the noise.

## erosion vs changepoint

Two different shapes of change: `erosion` finds a *gradual monotone drift* (worn down a little each step); `changepoint` finds an *abrupt level shift* (a jump at one point). Run `erosion` to answer "is this slowly sliding?" and `changepoint` to answer "did it suddenly break, and when?". A detected drift is a reason to investigate, not a mechanism - pair with the usual out-of-sample caution before acting on it.
