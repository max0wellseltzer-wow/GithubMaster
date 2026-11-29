---
name: influence-lens
description: Find the few observations, dates or assets a result is standing on - leverage and Cook's distance for regressions, jackknife influence for any statistic (mean, Sharpe, OLS slope, correlation, or your own function), leave-one-group-out, and the statistic recomputed without the top 1/5/10 supporters - with a ROBUST or LENSED verdict. Use this whenever Max has a backtest Sharpe, a fitted slope, an IC or a correlation and asks "is this carried by a handful of days?", "which trades make this work?", "what if I drop the best days/assets?", or before trusting any headline number. Pairs with backtest-verdict, bootstrap-ci, regime-split and deflated-sharpe.
---

# influence-lens

Gravitational lensing: a massive foreground galaxy bends the light of everything behind it, so the picture you see is shaped by one lens rather than by the field. A fitted statistic can be lensed the same way - three lucky days make a Sharpe, one crash makes a correlation, one asset makes a cross-sectional slope - and the average over everything else says something quite different.

The tool measures the lens directly. For regressions: leverage (diagonal of the hat matrix) and Cook's distance D_i = e_i^2/(p s^2) * h_ii/(1-h_ii)^2 (Cook 1977; rule of thumb D > 4/n - from memory, verify). For any statistic: the jackknife (Quenouille 1949, Tukey 1958) empirical influence I_i = (n-1)(theta_hat - theta_(-i)) and jackknife SE (from memory - verify), optionally leaving out a whole asset or date at a time. Then the drop test: remove the 1, 5, 10 units that prop the result up most and recompute. LENSED if dropping the top k (default 5) flips the sign or removes more than half the magnitude; otherwise ROBUST.

## The tool (ships with this skill)

`influence_lens.py` - pure stdlib + `matrix-lite`, selftest 7/7 (<1 s):

```
from influence_lens import lens, jackknife, ols_influence, STATS
lens(daily_returns, "sharpe")                    # verdict, stat, se_jack, drop{1,5,10}, top[...]
lens(pairs, "corr", k=1)                         # pairs = [(x, y), ...]
lens(rows, "slope", groups=asset_of_row)         # leave-one-ASSET-out
lens(data, my_function)                          # any callable statistic of a list
ols_influence(X, y)                              # beta, leverage, cooks_d, flagged (D > 4/n)
python influence_lens.py returns.csv --stat sharpe
```

Selftest: hat-matrix trace = p; a planted high-leverage outlier gets the top Cook's D; jackknife influence of the mean equals x_i - mean exactly; a zero-edge Sharpe carried by 3 planted days is LENSED while a genuine drift is ROBUST; a correlation built by one point is LENSED with that point ranked first; leave-one-asset-out names the planted asset; NaN is rejected.

## Uses and limits

- Jackknife is O(n) recomputations of the statistic - fine for thousands of points with these built-ins; an expensive custom statistic should use groups (by month, by asset) instead of single rows.
- LENSED is not "wrong": a real strategy can earn its money on rare days (trend following does). It means the evidence rests on few events, so the effective sample size is small - size the claim, the confidence interval and any paper position accordingly, and check those events were tradeable (no look-ahead, no bad prints).
- Dropping points that SUPPORT the result is deliberately adversarial; the mirror test (drop the top detractors) shows how good it could look and is not a rescue.
- Paper-only research tool; it judges evidence, it does not make a strategy tradeable.
