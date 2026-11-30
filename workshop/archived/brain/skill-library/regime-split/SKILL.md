---
name: regime-split
description: Evaluate a strategy's returns conditional on market regimes - per-regime n, mean, Sharpe, hit rate, max drawdown and block-bootstrap CI for the mean, a circular-shift permutation test of whether the edge really differs across regimes, pairwise difference CIs, and each regime's share of total PnL - with causal built-in labelers (trend up/down by trailing MA slope, high/low vol by trailing vol vs its expanding median) or Max's own labels. Use this whenever Max says a strategy "works in bull markets / high vol / trends", wants to know where the PnL came from, asks "is the edge only in one regime?", "should I switch this off in X?", or builds a regime filter or gate (paper-only research). Pairs with hmm-regimes, markov-chain, walk-forward-split, bootstrap-ci, signal-nulls, deflated-sharpe and drawdown-stats.
---

# regime-split

"It only works in uptrends" is a claim about a conditional edge, and it needs the same scrutiny as any other edge. This tool splits a return series by regime and gives each regime its own n, mean, Sharpe, hit rate, drawdown and an honest interval. It then tests whether the regimes really differ, because two noisy means will almost always look different. Finally it shows how much of the total PnL each regime produced. The built-in labelers use only past data, so a regime filter built on them can actually be traded.

## The tool (ships with this skill)

`regime_split.py`: pure stdlib, seeded, selftest 7/7.

```
from regime_split import regime_report, trend_labels, vol_labels
labels = trend_labels(returns, window=50)       # or vol_labels(returns, 50), or your own list
regime_report(returns, labels, min_n=30, block=20, n_boot=1000, n_perm=999, level=0.95, seed=0, periods=252)
# -> {regimes: {name: {n, mean, sd, sharpe, sharpe_ann, hit_rate, max_drawdown, pnl, pnl_share, status,
#                      ci_lo, ci_hi, ci_excludes_0}}, tested, pairwise: [{a, b, diff, ci_lo, ci_hi, significant}],
#     perm_p_value}
python regime_split.py --selftest
python regime_split.py data.csv --ret COL [--labels COL | --trend 50 | --vol 50] [--block 20] [--min-n 30]
```

- The labelers are causal: the label for return t uses returns 0..t-1 only. `trend_labels` takes the sign of the trailing moving-average slope of the log-price index, which equals the sign of the trailing window return. `vol_labels` compares trailing realized vol with the expanding median of past trailing vols. Warm-up rows get the label `(unlabeled)`, which is kept in the PnL shares and left out of the tests.
- The CIs come from a circular block bootstrap of (return, label) pairs, so the autocorrelation in both the returns and the labels is kept. `block` should be longer than the return autocorrelation lasts.
- `perm_p_value` comes from a circular shift of the label sequence against the returns, using the between-regime sum of squares. It asks whether the regime means differ more than they would if the labels had nothing to do with the returns. Measured size: 9/200 null worlds (4.5%) rejected at 5%.
- `pnl_share` sums to 1 including `(unlabeled)`. A losing regime has a negative share, and the others can then exceed 1. It is set to `None` if total PnL is about 0.
- Any regime with fewer than `min_n` observations is flagged `too_few` and gets no CI or test. A label list whose length differs from the returns is rejected.

Selftest headlines: with the edge only in A, A's CI is [0.0024, 0.0035], B's is [-0.0003, 0.0008], the difference is significant and p=0.001. A uniform edge gives p=0.26 with no significant difference. 2/100 null worlds were rejected. Rewriting the future changed 0 labels.

## Uses and limits

- Use it before adding a regime filter. If the difference test isn't significant, a filter is probably fitting noise. It also shows which regime is paying for the strategy (PnL share) and what the drawdown looks like inside each regime.
- If you tried several labelers, windows or thresholds, you searched, and the best p-value is optimistic. Deflate for it (`deflated-sharpe`, `signal-nulls`) and confirm on a holdout (`walk-forward-split`).
- Labels from a fitted model (`hmm-regimes`) are only causal if they are filtered, not smoothed. A smoothed HMM uses the future.
- Few regime switches mean few independent observations, however large n is. Read the block length and the number of switches before trusting a CI.
- Paper-only research. Nothing here places or sizes a trade.
