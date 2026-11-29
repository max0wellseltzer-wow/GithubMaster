---
name: regression-view
description: Finds the extreme points of a series, predicts each follow-up by shrinking toward the mean with the lag-one autocorrelation, and scores the prediction against what came next. Use this whenever Max is impressed or alarmed by one extreme reading and wants the expected follow-up. Pairs with winners-curse, half-life, skeptic-eye and pov-core.
---

# regression-view

A TIME lens of the point-of-view family (engine: pov-core). It looks one step past each extreme reading. Points with |z| >= k (default 1.5) get a follow-up forecast of mean + r * (x - mean), where r is the lag-one autocorrelation. Each forecast is scored against the next value and against the naive "it persists" forecast. A level series that wanders like a random walk is read on its changes, because its levels have no mean to come back to.

## The tool (ships with this skill)

```
python regression_view.py --selftest
python regression_view.py <file|series> [--json] [--opt k=1.5] [--opt on=levels|changes]
```
```python
from regression_view import apply
apply(returns, on="levels")["stats"]["winner"]      # 'regression' or 'persistence'
```
Example: `t7 change -6.8 (z -3.88) -> predicted +0.229, actual -0.7; realised shrink toward mean 84% (expected 97%)`

## Uses and limits

- r is a single lag-one number for the whole series, so regime changes and fat tails are not modelled. With few extremes the error comparison is noisy.
- The auto switch to changes is a heuristic (r > 0.9 or sd of changes < 0.6 x sd of levels). Force it with `on=`.
- Paper-only: it is a lens on past data, not a trading signal.
