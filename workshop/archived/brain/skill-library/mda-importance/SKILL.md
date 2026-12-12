---
name: mda-importance
description: Rank features by out-of-sample permutation importance (Mean Decrease Accuracy) - ridge model, purged + embargoed time-series k-fold, R^2 drop when each feature is shuffled in the held-out fold, mean/std/CI per feature, and 20 planted pure-noise probe features that every real feature must beat - contrasted with in-sample coefficient size, which ranks noise high. Use this whenever Max asks "which of these signals/features actually matter?", "is this indicator adding anything?", wants to prune a feature set, combine signals, or trusts a feature ranking from an in-sample fit, coefficient table or tree importance (paper-only research). Pairs with walk-forward-split, signal-nulls, ic-decay, signal-fusion, deflated-sharpe, bootstrap-ci and pbo-overfit.
---

# mda-importance

In-sample importance, such as coefficient size or tree impurity, rewards whatever the model managed to fit, and that includes noise. Mean Decrease Accuracy asks an out-of-sample question instead. Fit on the training folds, score on the held-out fold, then shuffle one feature in the held-out fold and measure how much the score drops. Shuffling a feature the model really uses costs accuracy, and shuffling noise costs nothing. To give "nothing" a concrete level, the tool adds pure-noise probe columns. A real feature has to beat the best probe.

## The tool (ships with this skill)

`mda_importance.py`: pure stdlib, seeded, selftest 8/8.

```
from mda_importance import mda, purged_folds
mda(X_columns, y, names=None, k=5, horizon=1, embargo=0, ridge=1.0, n_repeats=5, n_probes=20, seed=0)
# -> {base_r2_oos_mean, max_probe_importance, probe_sd, purged_per_fold,
#     features: [{feature, probe, mean, std_folds, ci_lo, ci_hi, ci_bonf_lo, ci_bonf_hi, beats_probes,
#                 significant_bonf, insample_abs_coef, insample_rank, mda_rank}]}
python mda_importance.py --selftest
python mda_importance.py data.csv --target y [--horizon 5] [--folds 5] [--embargo 0] [--probes 20] [--seed 0]
```

- `X_columns` is a list of feature columns. The model is ridge regression on standardized train-fold features. Importance is the drop in out-of-sample R^2 when the feature is shuffled, averaged over `n_repeats` shuffles.
- `horizon` is the label length: sample i's label covers [i, i+horizon-1]. Training samples whose label window overlaps the test fold's are purged, and `embargo` drops extra samples after the fold. The selftest checks the purge counts against a formula and finds 0 overlaps after purging.
- The CI is mean +- t * sqrt(se_folds^2 + sd(probe importances)^2). Fold spread alone is too narrow because the folds share one sample. Measured over pure-noise features, the fold-only CI covered 0 for 92/100 and the fold+probe CI for 98/100. `ci_bonf_*` and `significant_bonf` are Bonferroni-adjusted over the real features.
- `beats_probes`: the feature's mean is above the largest of the probe means. With 20 probes, a pure-noise feature passes about 1 time in 21.
- `insample_rank` is the ranking by |standardized ridge coefficient| on all the data. It's there for contrast only. In the selftest (n=80, 20 noise columns) it put 4 noise columns in the top 5, while none of those 20 beat the probes out of sample.
- A feature column whose length differs from the target is rejected. So is n < 10*k, and NaN/inf values. The probe RNG is namespaced, so a probe can't replay the caller's own `Random(seed)` stream.

Selftest headlines: real1 scored 0.873 and real2 0.313 against a max probe of 0.004 (OOS R^2 0.57). The noise features scored at most 0.0014 in absolute value, and all their CIs include 0. An exact duplicate of real1 splits it to 0.219 + 0.222.

## Uses and limits

- The substitution effect: when two features carry the same information, shuffling either one costs little, because the model still has the other. An exact duplicate splits real1 into two halves of about 1/4 each (MDA scales with coefficient squared). A noisy near-duplicate (real1 + 0.1 noise) gets about 0.02, because the model prefers the clean copy. Low MDA doesn't mean useless when a substitute exists. Cluster correlated features, or drop one, before reading the ranks.
- The model is linear (ridge). A feature that only matters nonlinearly or through an interaction will look unimportant. Transform it first.
- The importances are relative to this model, this target and this sample. Choosing features with MDA and then backtesting on the same data is still selection, so use a holdout (`walk-forward-split`) and deflate (`deflated-sharpe`, `pbo-overfit`).
- Paper-only research. Nothing here places or sizes a trade.
