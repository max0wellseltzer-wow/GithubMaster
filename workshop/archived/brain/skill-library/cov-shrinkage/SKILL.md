---
name: cov-shrinkage
description: Build a covariance matrix that is stable and invertible from short histories - Ledoit-Wolf (2004) shrinkage of the sample covariance toward a scaled identity, with the analytic optimal intensity delta, plus a positive-definiteness check. Use this whenever Max computes a covariance or correlation matrix for portfolio weights (min-variance, risk-parity, mean-variance), has many assets and few observations (n < p makes the sample covariance singular), gets wild or negative optimizer weights, or asks "why are my portfolio weights so extreme?" (paper-only research). Pairs with risk-parity, kelly-sizing, vol-targeting, garch-vol and monte-carlo-paths.
---

# cov-shrinkage

A sample covariance estimated from 60 days of 30 assets is mostly noise, and with fewer days than assets it can't be inverted at all. Optimizers then pile into whatever the noise made look uncorrelated. Ledoit-Wolf blends the sample matrix with a simple target (every asset gets the same variance, with no correlation). It picks the blend weight analytically, so there's nothing to tune.

## The tool (ships with this skill)

`ledoit_wolf.py` - pure stdlib, selftest 8/8:

```
from ledoit_wolf import sample_cov, ledoit_wolf, is_positive_definite
cov, delta = ledoit_wolf(rows)     # rows = observations (time), columns = assets
is_positive_definite(cov)          # Cholesky check before you invert it
python ledoit_wolf.py --selftest
# 25 assets / 15 obs: sample matrix singular, shrunk one invertible (delta 0.49); 5 assets / 3000 obs: delta 0.006
```

- `delta` is the weight on the target: near 1 means the data were too thin to trust, and near 0 means the sample matrix is fine.
- The tool uses the 1/n (maximum-likelihood) sample covariance, as in the paper.

## Uses and limits

Feed the shrunk matrix to `risk-parity` or any optimizer instead of the raw sample covariance. The identity target ignores the market factor. When assets share a common factor (most stocks do), shrinkage still helps on average but not in every sample: 23/30 wins and a 12% mean error cut in the selftest, against 30/30 when the truth really is identity-shaped. For equity books, a constant-correlation or single-factor target is the better next step (not built). Shrinkage fixes estimation noise, not regime change, so re-estimate on a rolling window. Paper-only.
