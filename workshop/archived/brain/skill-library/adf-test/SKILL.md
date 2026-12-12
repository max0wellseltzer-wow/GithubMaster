---
name: adf-test
description: Augmented Dickey-Fuller stationarity test on its own - is this series mean-reverting or a random walk? - with constant or constant+trend, chosen lags, and Dickey-Fuller (not normal) critical values. Use this whenever Max asks "is this stationary?", "does this spread/ratio/feature mean-revert?", or needs a unit-root check before regressing, pairing or modelling a series. Split out of frac-diff and cointegration; pairs with hurst, half-life and cointegration.
---

# adf-test

Regress the change in a series on its previous level. A strongly negative coefficient means the series gets pulled back toward its mean. Compare the t-stat against Dickey-Fuller critical values, which are stricter than normal ones.

## The tool (ships with this skill)

`adf.py` - pure stdlib, selftest 6/6:

```
from adf import adf
adf(x, lags=1, trend=False)   # -> {t, crit {1%, 5%, 10%}, stationary_5pct, n, lags}
```

## Uses and limits

It has low power on short samples: a slowly mean-reverting series often "fails" the test. A pass on one window is not a guarantee for the next. For residuals of a fitted pair, use `cointegration`, which applies the stricter Engle-Granger critical values.
