---
name: logistic-growth
description: Model growth that saturates at a carrying capacity (the S-curve) - simulate it, estimate the ceiling K from three points, and say where a value sits (early / accelerating / saturating / near capacity). Use this whenever Max models adoption/population/usage growth that will level off, wants to estimate a ceiling, distinguish "still growing" from "near saturated", or avoid mistaking an early S-curve for runaway exponential. Pairs with autocatalysis and allometry.
---

# logistic-growth

Nothing grows exponentially forever - resources run short and growth levels off at a carrying capacity. The logistic curve is the universal shape of that: exponential early, steepest at half-capacity, flattening toward the ceiling K. The expensive mistake is extrapolating the early part as pure exponential and forecasting infinity; the honest move is to recognize the S and estimate where the ceiling is.

## The tool (ships with this skill)

`logistic_growth.py` - pure stdlib, deterministic, selftest 7/7:

```
from logistic_growth import simulate, phase, estimate_capacity, fit
simulate(x0, r, K, steps)         # the S-curve trajectory (approaches K, never overshoots)
estimate_capacity(y1, y2, y3)     # K from three equally-spaced points of the curve; None when no rising S-curve fits
fit(y1, y2, y3)                   # {K, fraction, phase, growth, latest} - the one call to make on real data
phase(current, K)                 # early / accelerating / saturating / near capacity
python logistic_growth.py 687 695 741  # one line: K and phase, or "no logistic fit (...)" with the raw growth
python logistic_growth.py --selftest   # recovers K=100 exactly from three points
```

**K is never below the data.** The three-point closed form always returns some number; when it lands under the
latest observation the series is not on that curve (its growth re-accelerated, or it is pure exponential), so
`estimate_capacity` returns None and `fit` reports `no logistic fit (growth re-accelerated)` with the two raw steps
instead of a ceiling. `phase(current, K)` likewise refuses a value above K instead of calling it "near capacity".
Survey 2026-10-24: the skill count (687, 695, 741) gave K=685 below 741 and read "near capacity" (fraction 1.08);
now: `no logistic fit (growth re-accelerated): latest 741, raw growth +8, +46 - no ceiling estimate`.

## Uses

Projecting where adoption/userbase/usage will plateau, deciding whether there's headroom left or you're near saturation, sanity-checking an "exponential" forecast (is it actually logistic and about to bend?). `estimate_capacity` needs three clean, equally-spaced points on the curve. Contrast with `autocatalysis`, which detects unbounded exponential/accelerating growth (no ceiling), and `allometry`, which fits how one quantity scales with another.
