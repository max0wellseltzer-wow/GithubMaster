---
name: frac-diff
description: Fractionally difference a price series (Lopez de Prado's fixed-width-window FFD) to find the smallest d that passes an ADF stationarity test while keeping as much memory (correlation with the original level) as possible - with a causal fixed backward window, a built-in ADF test, and a "level weight" diagnostic showing how much raw random walk is still inside. Use this whenever Max builds model features from prices, debates prices vs returns as inputs, asks "is this feature stationary?", wants features that keep long memory without trending, or sees a model that fits price levels suspiciously well (paper-only research). Pairs with hurst, cointegration, hac-regression, triple-barrier and walk-forward-split.
---

# frac-diff

Feed a model raw prices and it learns the trend. Feed it returns and it loses all memory of where the price level is. Fractional differencing sits in between: with d between 0 and 1 the result is (more nearly) stationary, but it still tracks the price level. The usual recipe is to use the smallest d that passes a stationarity test.

## The tool (ships with this skill)

`frac_diff.py` - pure stdlib, selftest 9/9:

```
from frac_diff import ffd_weights, frac_diff, adf_t, min_d, level_weight
y = frac_diff(log_prices, d=0.4, thresh=1e-4)    # leading None values = warm-up window
min_d(log_prices)   # -> {d, adf_t, crit (-2.86), corr_with_original, level_weight, table}
python frac_diff.py --selftest
# random walk, 1500 bars: min d = 0.2 (ADF -3.26), corr with original 0.92 vs 0.05 for returns; level weight 0.25
```

- `thresh` truncates the weights. A smaller value gives a longer window and more warm-up bars lost (497 bars at d = 0.2 with 1e-4).
- Output at bar t uses bars ≤ t only. The selftest rewrites the future and checks the output doesn't change.

## Uses and limits

Read the **level weight** before trusting a "stationary" result. It is the share of the raw price level still inside the output. On a pure random walk, theory says any d < 0.5 leaves a random walk in the series. Yet the selftest's ADF passed at d = 0.2, because ADF has little power on about 1,000 bars and the truncated window keeps a quarter of the level. So a small min-d is a low-power pass, not proof of stationarity. Use it as a feature-engineering heuristic and check features out of sample (`walk-forward-split`). ADF here uses one lag and the large-sample 5% critical value. Paper-only.
