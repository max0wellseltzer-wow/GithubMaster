---
name: signal-fusion
description: Breed two trading signals into an ensemble and keep it ONLY on hybrid vigor - the child is accepted only if its risk-adjusted return beats BOTH parents, and a cross of near-identical signals is correctly rejected as sterile. Use this whenever Max wants to combine, blend, ensemble, or average two signals/strategies/indicators, asks whether two signals are worth fusing, wants independence-weighted or diversified signal combination, or asks "is the combo better than the parts?". A sex skill (signal x signal -> ensemble) in the cross-breed family; pairs with signal-nulls and doubt-mind.
---

# signal-fusion

Two signals bred into one are only worth keeping if the child shows **hybrid vigor** - a higher Sharpe than either parent. This is heterosis, and it is also exactly why diversification works: two *independent* edges fuse into a lower-variance, higher-Sharpe child, while two near-identical (redundant) signals are an inbred cross with no vigor - the ensemble is one bet wearing two hats. The skill's job is to make you prove the vigor before you believe the ensemble.

## The tool (ships with this skill)

`signal_fusion.py` - pure stdlib, deterministic, selftest 5/5:

```
from signal_fusion import fuse, sharpe, vigor_verdict
v = vigor_verdict(returns_a, returns_b)          # -> child Sharpe vs both parents + KEEP/STERILE
python signal_fusion.py --selftest               # shows independent edges KEEP, identical ones STERILE
```

- **fuse(a, b, mode)** - `average` (the diversifying equal-weight cross) or `sign_vote` (trade only where both agree, a conservative cross).
- **vigor_verdict(a, b)** - breeds the child and returns both parents' and the child's Sharpe with a verdict: **KEEP (hybrid vigor)** only if the child beats both, else **STERILE (no vigor over parents)**.

## Why the vigor gate matters

An ensemble that does not beat its best parent is not an ensemble - it is dead weight plus the worse signal's noise. Demanding the child beat BOTH parents is the honest bar (a cross-breed heterosis test). Before trusting a KEEP, give the child the full significance treatment in **signal-nulls** (a higher in-sample Sharpe can still be a multiplicity artifact), and remember Sharpe here is per-period and cost-free - charge costs before believing it (paper-only).
