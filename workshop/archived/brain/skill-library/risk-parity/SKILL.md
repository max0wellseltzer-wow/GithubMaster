---
name: risk-parity
description: Compute risk-parity portfolio weights from a covariance matrix - inverse-volatility and equal-risk-contribution (ERC, or custom risk budgets) - with each asset's risk contribution and the portfolio volatility, long-only and summing to 1. Use this whenever Max wants to size or combine several assets, strategies or signals so that no single one dominates the risk, asks for risk parity, ERC, inverse-vol or vol-weighted allocation, risk budgets, "how much risk does each position contribute?", how to weight a basket or a set of strategy sleeves, or needs a covariance matrix from return series. Pairs with kelly-sizing, drawdown-stats and garch-vol.
---

# risk-parity

Equal-dollar weights let the most volatile holding drive most of the portfolio's risk. Risk parity sizes positions by risk instead. Inverse-vol weights each asset by 1/sigma and ignores correlations. ERC weights make every asset contribute the same share of portfolio volatility, RC_i = w_i (S w)_i / sigma_p, so they do account for correlations: two highly correlated assets get trimmed together.

## The tool (ships with this skill)

`risk_parity.py` - pure stdlib, selftest 12/12:

```
from risk_parity import covariance, inverse_vol_weights, erc_weights, risk_contributions
S = covariance([rets_a, rets_b, rets_c])       # sample covariance, one return list per asset
w = erc_weights(S)                              # or erc_weights(S, budgets=[4, 3, 2, 1])
risk_contributions(S, w)                        # -> {vol, rc (sums to vol), pct (sums to 1)}
python risk_parity.py --selftest                # 4-asset correlated cov: ERC risk shares equal to 1.5e-14
```

- ERC is solved by cyclical coordinate descent on min 0.5 x'Sx - sum b_i ln x_i. Each update is the positive root of a quadratic, so the weights are strictly positive. They are normalized to sum to 1.
- It rejects a non-square, non-symmetric, or non-positive-diagonal covariance. ERC also rejects a matrix that is not positive definite (Cholesky check).
- Exact references in the selftest: for a diagonal covariance ERC equals inverse-vol, for 2 assets ERC equals inverse-vol at any correlation, and the budgets 40/30/20/10 are hit to 5e-15.

## Uses and limits

Use it to combine strategy sleeves or signals so that none dominates risk, to weight a crypto or ETF basket, or to check how concentrated the risk of an existing allocation really is (`risk_contributions` on any weights). The main caveat is that covariances are estimated with error and drift over time. The weights inherit that error, and ERC equalizes *estimated* risk, not future risk, so use enough history, consider a `garch-vol` forecast for the diagonal, and rebalance with care. It says nothing about expected returns. That is `kelly-sizing`'s job, which sizes by edge, while this sizes by risk. Anything trading-related is paper-only research.
