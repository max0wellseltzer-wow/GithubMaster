---
name: log-lens
description: Puts a positive series on a log scale and tests whether its change is additive or multiplicative by comparing straight-line fits and move-size scaling on both scales. Use this whenever Max looks at a growing price or count and wants to know if the steps are percent-like or fixed-size. Pairs with allometry, marginal-view and pov-core.
---

# log-lens

A **distort** lens with a purpose. It bends the y-axis to a log scale and asks which scale makes the process boring. If the step sizes stop depending on the level once logged, the process is multiplicative, made of percent-like steps. If they were already level-free on the raw scale, it is additive, made of fixed-size steps.

## The tool (ships with this skill)

`log_lens.py`: pure stdlib on top of pov-core. Selftest 7/7.

```
python log_lens.py <positive series> [--opt top=3] [--json]
python log_lens.py --selftest
from log_lens import apply
```

Example (pov-core probe series):

```
[log-lens] (series) INDISTINGUISHABLE change (range x1.13); total log change +0.093 = +9.8%
  - range max/min = 1.13; |step| vs level: raw corr -0.00, log corr -0.03
```

The verdict is MULTIPLICATIVE, ADDITIVE, MIXED or INDISTINGUISHABLE. It is INDISTINGUISHABLE whenever max/min is under 1.5. The output also gives an R^2 straight-line fit on each scale and the top moves by absolute size and by percent size, which rank differently on a long climb.

## Uses and limits

- Refuses zero or negative values. Shift them yourself if that makes sense.
- Correlation of |step| with level is a coarse test. Volatility clustering can mimic level dependence.
- Paper-only on prices. For scaling laws between two variables, use allometry.
