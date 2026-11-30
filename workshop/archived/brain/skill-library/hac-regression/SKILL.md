---
name: hac-regression
description: Run OLS regressions with Newey-West HAC (heteroskedasticity- and autocorrelation-consistent) standard errors, so t-stats stay honest on overlapping returns, persistent predictors and volatility clustering - multiple regressors, intercept, OLS vs HAC errors side by side, p-values, R^2. Use this whenever Max regresses returns on a signal/predictor/factor, asks "is this predictor significant?", uses overlapping or multi-day forward returns, reports a t-stat or beta from time-series data, or wants to test whether a factor explains returns (paper-only research). Pairs with walk-forward-split, deflated-sharpe, bootstrap-ci, cointegration and triple-barrier.
---

# hac-regression

Regress a 10-day forward return on a predictor, sampled daily, and neighbouring rows share 9 of their 10 days. Plain OLS treats them as independent and reports t-stats far too large. Newey-West HAC errors add up the residual autocorrelations (with declining Bartlett weights) out to a chosen lag, so the standard error reflects how much independent information the data really holds.

## The tool (ships with this skill)

`hac_regression.py` - pure stdlib (Gauss-Jordan OLS + Newey-West sandwich), selftest 7/7:

```
from hac_regression import ols
fit = ols(y, [x1, x2], lags=9)          # intercept added; one list per regressor
fit["coef"], fit["se_ols"], fit["se_hac"], fit["t_hac"], fit["p_hac"], fit["r2"]
python hac_regression.py --selftest
# a predictor with NO relation to overlapping 10-bar returns: OLS "significant" in 48% of 200 trials, HAC(12) in 12%
```

- Set `lags` to at least the overlap (horizon - 1), and preferably more. The default is the Newey-West plug-in floor(4·(n/100)^(2/9)), which is far too small for long overlaps. `lags=0` gives White heteroskedasticity-robust errors.
- The tool rejects singular designs (a duplicated or constant regressor) and length mismatches.

## Uses and limits

Use it for any significance claim from a time-series regression. HAC reduces false positives but does not eliminate them: 12% against a nominal 5% in the selftest, because a persistent predictor plus heavy overlap is still hard to handle. For borderline results, confirm with a block bootstrap (`bootstrap-ci`) or by sampling non-overlapping rows. If many predictors were tried, deflate for the search (`deflated-sharpe`, `signal-nulls`). In-sample significance is not out-of-sample skill (`walk-forward-split`, `forward-score`). The regression is linear and uses normal-approximation p-values. Paper-only.
