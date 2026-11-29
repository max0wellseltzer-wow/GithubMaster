---
name: allometry
description: Fit a power-law scaling Y = a*X^b and read the exponent - is a quantity sub-linear, linear, or super-linear in another? Use this whenever Max wants to know how cost/time/resource scales with size (does doubling the input quadruple the work?), fit a scaling law, estimate a growth exponent, check for economies or diseconomies of scale, or asks "how does X scale with Y?". Pairs with autocatalysis and hurst.
---

# allometry

In biology, metabolic rate scales as mass^0.75 and bone strength as mass^0.67 - not linearly, by a power law, and the EXPONENT tells the story. Engineering quantities scale the same way: if doubling the input quadruples the runtime the exponent is 2 (super-linear - a scaling problem brewing), and if it grows only 1.7x the exponent is ~0.75 (sub-linear - economies of scale). Fitting the power law turns "it gets slower as it grows" into a precise exponent you can reason about and extrapolate.

## The tool (ships with this skill)

`allometry.py` - pure stdlib (log-log OLS), deterministic, selftest 6/6:

```
from allometry import fit_power_law
fit_power_law(sizes, costs)   # -> {exponent, coefficient, r2, regime}
python allometry.py --selftest   # recovers exponents 0.75, 2.0, 1.0; flags a non-power relation by low r2
```

- **exponent** < ~1 is sub-linear (economies of scale), ~1 linear, > ~1 super-linear (costs outrun size).
- **r2** is the fit quality in log-log space - a low r2 means the relationship is NOT a clean power law (check it before trusting the exponent).

## Uses and a caveat

Measuring how runtime/memory/cost scales with input size, how a metric scales with userbase, whether a system has economies or diseconomies of scale. Fit over a range spanning several multiples of the input (a power law needs span to be identifiable), and watch `r2` - if it's low the data isn't really a power law and the exponent is meaningless. When the growth is in TIME (accelerating vs steady) use `autocatalysis`; when you want a series' memory character use `hurst`.
