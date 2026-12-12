---
name: changepoint
description: Find where a series tips into a new regime - the single most likely mean-shift point - and report how much of the variance that split explains, so a real tipping point is distinguished from noise. Use this whenever Max asks when a metric/behavior changed, where a level shift or regime break happened, when a trend started or a process broke, wants to segment a time series, or asks "did something change here, and when?". Pairs with hurst and erosion/decay thinking.
---

# changepoint

Water doesn't cool smoothly into ice - at 0C it abruptly reorganizes. Series do this too: a mean holds, then shifts; a process runs in one regime, then another. This finds the single most likely tipping point - the split into two constant-mean segments that best reduces the leftover variance - and, crucially, reports HOW MUCH variance that split explains, so you can tell a genuine phase transition from a split that noise would produce anyway.

## The tool (ships with this skill)

`changepoint.py` - pure stdlib, deterministic, selftest 7/7:

```
from changepoint import changepoint
r = changepoint(series, min_reduction=0.25)
# r = {index, left_mean, right_mean, variance_reduction, detected, n}
python changepoint.py --selftest   # locates a level shift at ~50; flat noise reports no changepoint
```

- **variance_reduction** (0..1) is the strength of the break - how much of the series' variance the split removes. A clean level shift is near 1; noise is near 0.
- **detected** is True only when the reduction clears `min_reduction`, so noise isn't called a changepoint. Raise the threshold to be stricter.

## Use it well

It finds ONE best mean-shift - the clearest tipping point. For multiple regimes, apply it recursively to each segment (and raise `min_reduction` to avoid splitting noise). It detects a shift in LEVEL; pair with `hurst` to characterize the regime on either side (trending vs reverting), and treat a detected changepoint as a hypothesis to confirm out-of-sample, not proof the regime really changed - a single break found by scanning every split is exactly the kind of thing that wants a `pre-register`'d forward check before you act on it.

## min_detectable_shift (inverse, added 2026-10-16)

The same question turned around: instead of "is there a break in this series?", "how big a break could hide in data this size?". Before calling a quiet series "no regime change", ask what change it was even able to show.

```
from changepoint import min_detectable_shift
min_detectable_shift(n_before=60, n_after=40, sigma=1.0, alpha=0.05, power=0.8)   # ~0.57 sigma
```

It returns the smallest mean shift that a two-sided known-sigma two-sample test, told WHERE the break is, detects with probability `power` at level `alpha`: `(z_{1-alpha/2} + z_power) * sigma * sqrt(1/n_before + 1/n_after)`. Not knowing the location (what `changepoint` itself faces) only makes detection harder, so treat the number as a floor: any shift smaller than it can hide, and some larger ones can too. Use a sigma measured within one regime, not across the suspected break. The selftest checks it by simulation: at the returned shift the detection rate lands within 0.06 of the requested power.
