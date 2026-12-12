---
name: ewma-vol
description: Causal exponentially weighted volatility on its own - vol[t] from returns up to t, plus a one-bar-lagged sizing_vol that is safe for sizing bar t without look-ahead, and annualization. Use this whenever Max needs a quick rolling/EWMA volatility, vol-scales anything, sets volatility-based stops or barriers, or wants to make sure a vol estimate isn't peeking at the current bar. Split out of triple-barrier and vol-targeting; pairs with garch-vol, vol-targeting and ring-buffer.
---

# ewma-vol

A volatility estimate that only looks backwards. `ewma_vol` includes the current bar, which is what you want for labelling after the close. `sizing_vol` stops one bar earlier, which is the honest number for sizing a position at that bar.

## The tool (ships with this skill)

`ewma_vol.py` - pure stdlib, selftest 6/6:

```
from ewma_vol import ewma_vol, sizing_vol, annualize
ewma_vol(returns, span=20); sizing_vol(returns, span=20); annualize(vol, 252)
```

## Uses and limits

It assumes a zero mean and a single decay rate. For volatility clustering with mean reversion and forecasts, use `garch-vol`.
