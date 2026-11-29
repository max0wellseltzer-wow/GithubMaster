---
name: antifragile
description: Determine whether a payoff GAINS from volatility (convex / antifragile), is HARMED by it (concave / fragile), or is indifferent (linear / robust) - via the Jensen gap. Use this whenever Max wants to know if a strategy/position/system benefits from bigger swings, has optionality or hidden fragility, should prefer or avoid volatility, or asks "does disorder help or hurt this?". Pairs with signal-nulls and supersaturation.
---

# antifragile

Some things gain from disorder and some are destroyed by it, and the shape of the payoff curve tells you which. A convex payoff (bends upward) does BETTER when outcomes swing wildly than when they sit still - that's optionality, antifragility. A concave payoff (bends down, or is capped) is hurt by the same volatility - fragility. The test is Jensen's inequality: compare the average payoff at two symmetric shocks to the payoff at the center. Positive gap = convex = volatility helps.

## The tool (ships with this skill)

`antifragile.py` - pure stdlib, deterministic, selftest 6/6:

```
from antifragile import jensen_gap, classify
classify(payoff_fn, x, d)   # -> {jensen_gap, label: antifragile | fragile | robust}
python antifragile.py --selftest
```

- A positive Jensen gap at center `x` with shock `d` means convex (antifragile); negative means concave (fragile); near zero means linear (robust/indifferent).

## Uses

Deciding whether a position benefits from volatility (long optionality) or suffers from it (short gamma, a capped upside with open downside), spotting hidden fragility (a payoff that looks fine at the center but is concave under stress), or confirming a barbell/optionality structure is genuinely convex. It diagnoses the payoff's CURVATURE; pair with `signal-nulls` before trusting that a measured convex edge is real, and with `supersaturation` when the concern is a fragile system building toward a sudden break.
