---
name: sharpe-diff
description: Test whether one strategy's Sharpe ratio is really higher than another's on the same dates - the Jobson-Korkie z-test with Memmel's correction (uses the correlation between the two, so tweaked variants of one idea get a sharp test) and a paired circular block bootstrap CI for the Sharpe difference (no normality assumption). Use this whenever Max compares two strategies, a strategy vs its benchmark, an old vs new parameter set, or a variant vs the original, asks "is B actually better than A?", or is about to switch to a version because its backtest Sharpe is higher (paper-only research). Pairs with deflated-sharpe, bootstrap-ci, pbo-overfit, walk-forward-split and hac-regression.
---

# sharpe-diff

"Version B has Sharpe 1.3 and A has 1.1, so switch" is usually noise, unless the two are so correlated that a small gap is real. That second case is the one the usual eyeball test misses. Two variants of one strategy share most of their day-to-day noise, so the difference between them is measured far more precisely than either Sharpe alone. This tool tests the difference on paired returns in two ways: Jobson-Korkie (fast) and a block bootstrap (robust).

## The tool (ships with this skill)

`sharpe_diff.py` - pure stdlib, selftest 7/7:

```
from sharpe_diff import sharpe, jobson_korkie, bootstrap_diff
jobson_korkie(a, b)                 # -> {sr_a, sr_b, diff, rho, se, z, p}
bootstrap_diff(a, b, block=10)      # -> {diff, lo, hi, p_le_0}   (95% CI for SR_a - SR_b)
python sharpe_diff.py --selftest
# equal true Sharpes: 5.2% false positives at 5%; correlated variants (rho 0.98): paired p 1e-12 vs unpaired p 0.28
```

- Pass returns aligned on the same dates. Sharpes are per-period.
- Use `bootstrap_diff` when returns are fat-tailed or autocorrelated. Set `block` to roughly the autocorrelation length.

## Uses and limits

Use it for any A-vs-B decision. If B was chosen as the best of many variants, this test is too lenient: correct for the search with `deflated-sharpe` and `pbo-overfit`. Jobson-Korkie assumes iid, roughly normal returns. The bootstrap relaxes that but still assumes the sample period is representative. A significant in-sample gap still has to show up out of sample (`walk-forward-split`, `forward-score`). Paper-only.
