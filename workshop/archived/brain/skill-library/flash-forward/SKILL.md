---
name: flash-forward
description: Extrapolates a series' linear and exponential trends to a horizon and flags the first step where the projection becomes absurd - negative where values are positive, beyond a cap, or many times the observed range. Use this whenever Max or a report says if this keeps going and nobody checked where it ends. Pairs with pov-core, logistic-growth, long-now and fermi-estimate.
---

# flash-forward

A **time** lens that runs the trend forward until it breaks. It fits a LINEAR trend and, when every value is positive, an EXPONENTIAL one. Each is then projected step by step to the horizon (default 5x the history). A projection turns ABSURD at the first step where it goes negative although history never did, leaves the observed band by more than `k` ranges (default 3), or crosses an explicit `cap` such as the world population or a market's total size. The step where each story breaks is a bound on how far "if this keeps going" can be said.

## The tool (ships with this skill)

`flash_forward.py` - pure stdlib on pov-core, selftest 7/7. Reads `series`.

```
python flash_forward.py users.csv --opt horizon=365 --opt cap=8e9
python flash_forward.py --selftest
```
Example: `[flash-forward] (series) history 24 steps, band [59.4, 148.3]: the trend story breaks 86 step(s) ahead (3.6x the history length)`

## Uses and limits

- Use it on growth claims, user counts, equity curves, cache sizes and nightly runtimes.
- It extrapolates on purpose. It is not a forecast, and logistic-growth fits the saturating alternative.
- The band rule (`k` ranges) is a convention. Set `cap` when a real ceiling is known.
- Paper-only.
