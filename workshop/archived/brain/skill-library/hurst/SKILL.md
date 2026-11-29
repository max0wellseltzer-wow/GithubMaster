---
name: hurst
description: Estimate the Hurst exponent of a series to classify it as trending/persistent (H>0.55), mean-reverting/anti-persistent (H<0.45), or a random walk / no memory (H~0.5) - a model-free read on whether a series has memory and which kind. Use this whenever Max asks if a price/metric/time-series is trending vs mean-reverting, whether a process has momentum or reverts, whether a series is predictable or a random walk, or wants to pick a trend-following vs mean-reversion stance. Pairs with signal-nulls and test-a-condition.
---

# hurst

The Hurst exponent asks how a series' spread grows as you look over longer windows, and that one number says a lot: H ~ 0.5 means no memory (a random walk - past moves don't inform future ones); H > 0.5 means persistent (moves tend to continue - a trending regime); H < 0.5 means anti-persistent (moves tend to reverse - a mean-reverting regime). It is one of the few honest, model-free ways to ask "does this thing have memory, and should I trend-follow or fade it?".

## The tool (ships with this skill)

`hurst.py` - pure stdlib (rescaled-range R/S), deterministic, selftest 6/6:

```
from hurst import hurst
hurst(series)   # -> {hurst, regime, n}   (needs a few hundred points to be stable)
python hurst.py --selftest   # iid ~0.56, a wandering series ~0.99, an anti-correlated one ~0.34
```

## Read it honestly

- **Feed it the series you actually care about.** R/S reads a *wandering/integrated* series (a price level that drifts) as persistent, iid noise as ~0.5, and a fast-reverting series as anti-persistent.
- **It needs length.** Under ~128 points the estimate is noisy; the tool returns `None` rather than guess on a tiny series.
- **Small-sample bias runs high** - a true-0.5 series often estimates ~0.55 at moderate N, so treat the bands as soft and corroborate a regime call with an out-of-sample test (`test-a-condition`) before trading it. H is a lens, not a verdict; it tells you which hypothesis to pre-register, not that the edge is real.
