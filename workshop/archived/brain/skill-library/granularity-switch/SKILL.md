---
name: granularity-switch
description: Regroups a series' step changes into blocks of 1 to 8 steps and tests whether the conclusions (drift sign, share of up periods, autocorrelation sign) stay stable across grains. Use this whenever Max draws a conclusion from daily or hourly bars and wants to know if it depends on the bar size. Pairs with small-multiples, hurst and pov-core.
---

# granularity-switch

A **scale** lens on the bar size. The same history gives different verdicts at different grains. A zigzag that is 50% up bars at 1 step can be 100% up at 2 steps. Reversion at one grain can be trend at another. The lens re-buckets the steps and reports which conclusions hold at every grain and which depend on the bar size.

## The tool (ships with this skill)

`granularity_switch.py`: pure stdlib on top of pov-core. Selftest 7/7.

```
python granularity_switch.py <series> [--opt mode=auto|levels|increments] [--json]
python granularity_switch.py --selftest
from granularity_switch import apply
```

Example (pov-core probe series):

```
[granularity-switch] (series) 4 grains (1-4 steps); unstable conclusions: autocorrelation sign
  - UNSTABLE: 'autocorrelation sign' changes with bar size (first change at grain 2): b1=0, b2=-, b3=-, b4=-
```

Steps are summed into non-overlapping blocks of 1, 2, 3, 4, 6 and 8, keeping grains that give 4+ blocks. At each grain the lens records the drift sign, whether most blocks are up, the lag-1 autocorrelation sign (zero within 0.05) and the variance ratio var(block) / (b * var(step)).

## Uses and limits

- Only non-overlapping blocks. With few blocks, the coarse grains are noisy, and that noise is part of the answer.
- It reports instability without saying which grain is right. Use hurst or aperture-sweep for a continuous window scan, and zoom-ladder for feature appearance across power-of-two resolutions.
- Paper-only.
