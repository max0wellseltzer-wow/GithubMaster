---
name: cointegration
description: Test whether two price series are genuinely tied together (cointegrated) with the Engle-Granger two-step test - hedge ratio by OLS, then an augmented Dickey-Fuller test on the spread against Engle-Granger critical values - plus the spread's mean-reversion half-life; rejects the spurious-regression trap where unrelated random walks show high R^2. Use this whenever Max looks at pairs trading, a spread or basis, statistical arbitrage, "do these two move together?", or a hedge ratio between two assets (paper-only research). Pairs with half-life, hurst and signal-nulls.
---

# cointegration

Two prices that wander in the same direction aren't necessarily tied together. Regress one random walk on an unrelated one and you'll often get an impressive R² that means nothing: the spurious regression trap. The right question is whether the SPREAD (y minus the hedge ratio times x) is stationary, meaning it keeps getting pulled back toward its mean. That's what Engle-Granger tests, using the stricter Engle-Granger critical values, not the plain Dickey-Fuller ones.

## The tool (ships with this skill)

`cointegration.py` - pure stdlib (OLS + ADF), selftest 6/6:

```
from cointegration import engle_granger
engle_granger(y, x, lags=1)
# -> {hedge_ratio, intercept, r2, adf_t, crit_5pct (-3.34), cointegrated, half_life}
python cointegration.py --selftest   # true pairs 10/10 detected; independent random walks 0/10 false positives
```

- `cointegrated` is True when the spread's ADF t-stat is below the 5% Engle-Granger critical value. `half_life` (in periods) tells you how fast the spread reverts.

## Honesty limits

This is an in-sample test, and cointegration relationships break (mergers, regime changes, a changed business). Test the hedge ratio and half-life on a holdout (`walk-forward-split`) and price in costs: a half-life of a few bars may not cover the round trip. If you screened many pairs, about 5% of unrelated pairs will pass by chance, so deflate for the search (`signal-nulls`, `deflated-sharpe`). Paper-only.
