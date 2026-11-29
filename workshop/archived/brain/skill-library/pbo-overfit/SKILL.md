---
name: pbo-overfit
description: Estimate the Probability of Backtest Overfitting (Bailey, Borwein, Lopez de Prado & Zhu) by combinatorially symmetric cross-validation - over every way of splitting time blocks into in-sample/out-of-sample halves, how often does the in-sample winner land below the out-of-sample median? Use this whenever Max chose a best strategy/parameter set from many candidates and wants to know if that selection process works at all, asks "is my optimization overfitting?", or compares a whole family of backtests. Pairs with deflated-sharpe, walk-forward-split and signal-nulls.
---

# pbo-overfit

This asks a different question from "is my best strategy good?". It asks "does my way of PICKING the best strategy work?". It tries every symmetric split of the history: pick the in-sample winner, then see where it ranks out-of-sample. If selection has no skill, the winner lands below the median about half the time, so PBO ≈ 0.5. If the in-sample winner reliably holds up, PBO is near 0. No single holdout is chosen arbitrarily, because every split is used.

## The tool (ships with this skill)

`pbo.py` - pure stdlib, selftest 6/6:

```
from pbo import pbo
pbo(returns_matrix, blocks=8)   # rows = time, columns = candidate strategies -> {pbo, n_splits, median_logit}
python pbo.py --selftest        # 20 noise strategies: PBO 0.63 (coin flip); one real edge among them: PBO 0.0
```

- `blocks` must be even. 8 gives C(8,4) = 70 splits. More blocks means more splits but shorter blocks.
- The selection metric is the mean return per column. Pass Sharpe-like columns, or adapt `_score`, for other metrics.

## Uses and limits

Run it on the full candidate matrix from any parameter sweep or strategy search. A PBO near 0.5 means your best result is mostly noise, however good it looks. Blocks shuffle time, so keep blocks long relative to any autocorrelation. Use `deflated-sharpe` alongside it (multiple-testing-adjusted significance of the winner) and `walk-forward-split` (no label leakage).
