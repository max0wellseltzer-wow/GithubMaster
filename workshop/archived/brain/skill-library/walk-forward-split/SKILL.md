---
name: walk-forward-split
description: Build train/test splits for time series that cannot leak the future - rolling or expanding walk-forward windows with a gap, and purged + embargoed k-fold (Lopez de Prado) that removes training samples whose label window overlaps the test fold - plus a leakage checker that proves a split set is clean for a given label horizon. Use this whenever Max backtests, cross-validates, tunes or trains anything on time-ordered data (prices, returns, features with forward-looking labels), or asks "is my backtest leaking / how do I split this honestly?". Pairs with pre-register, forward-score, deflated-sharpe and pbo-overfit.
---

# walk-forward-split

The fastest way to fake a backtest is to let the model see the future. Shuffled k-fold does it openly. Time-ordered folds do it quietly: if a training sample's label is the return over the next h bars, the training samples just before a test block already "know" part of it. This builds splits that rule that out, and a checker that proves it.

## The tool (ships with this skill)

`walk_forward.py` - pure stdlib (indices only), selftest 7/7:

```
from walk_forward import walk_forward, purged_kfold, check_leakage
walk_forward(n, train_size=500, test_size=100, gap=10, expanding=False)
purged_kfold(n, k=5, horizon=10, embargo=5)
check_leakage(splits, horizon=10)     # [] means no training label reaches into its test fold
python walk_forward.py --selftest     # shows plain k-fold LEAKS at horizon 8; purged k-fold doesn't
```

- **horizon** is how far forward each label looks; set the walk-forward `gap` to at least that. **embargo** drops samples right after a test fold, because serial correlation bleeds forward.

## Uses and limits

Use it to split any time-series model evaluation, parameter search or feature test. Clean splits stop leakage but not over-searching. If you tried many configurations, deflate the winner (`deflated-sharpe`) and check selection overfitting (`pbo-overfit`). The only true out-of-sample is the future (`forward-score`).

## reverse (inverse, added 2026-10-16)

Run time backwards. Train on the later data and test on the earlier data, keeping the same gap:

```
from walk_forward import walk_forward, check_reverse_leakage
rv = walk_forward(n, train_size, test_size, gap=h, reverse=True)   # each train window lies AFTER its test window
check_reverse_leakage(rv, horizon=h)                                # [] means no test label reaches into train
```

This is a stability check, not a backtest, because no real trader ever trains on the future. If a rule's edge holds forward but fails backward (or the reverse), the relationship changed over time: it is not stationary, and the forward result depends on when you happened to look. If both directions agree, you have some evidence the effect is stable. The gap must be at least the label horizon in this direction too, since a test label at the end of its window would otherwise look into the training bars.
