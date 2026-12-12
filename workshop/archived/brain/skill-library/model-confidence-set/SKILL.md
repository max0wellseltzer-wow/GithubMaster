---
name: model-confidence-set
description: Hansen-Lunde-Nason Model Confidence Set - from a loss matrix (rows = periods, columns = models or strategies, lower = better) return the SET of models not significantly worse than the best at level alpha, with an MCS p-value per model, using one shared circular block bootstrap (keeps autocorrelation and cross-model correlation). Answers "which of these are tied for best?" instead of crowning one winner by noise. Use this whenever Max compares several forecasters, signals, parameter sets or strategies on the same periods, asks "which model is best?", "are these really different?", "can we drop any of these?", "is the winner just lucky?", or before promoting one of many variants. Paper-only research. Pairs with sharpe-diff, signal-nulls, fdr-control, deflated-sharpe, pbo-overfit and bootstrap-ci.
---
# model-confidence-set

## The problem (2026-10-16)
Deep mine C (checked against main on 2026-10-16) found the OSS_RESEARCH plan's Model Confidence Set never built:
tv-tests/harness/multitest.py has Reality Check, SPA and Romano-Wolf, which all ask "does ANY model beat a
benchmark?". None answers the question a model comparison actually needs: "which models could be the best?".
Picking the top row of a loss table crowns a winner even when three models are statistically tied, and the
"winner" then fails forward. The MCS keeps every model the data cannot separate from the best and drops only the
ones that are reliably worse.

## Procedure
1. Build the loss matrix on the SAME periods for every model (out-of-sample losses: squared error, negative
   return, cost-adjusted loss). Lower must be better; for returns pass the negative.
2. Choose alpha (0.10 is Hansen's usual; 0.25 for a looser set) and a block length near the autocorrelation
   span (default round(T^(1/3))). Write both down before running.
3. Run `mcs.py`. Read the set, not the ranking: every model with p_mcs >= alpha is in.
4. One model in the set = a real winner. Many = the data cannot tell them apart; pick by cost, simplicity or
   prior, never by the in-sample rank. Report the set size beside any "best model" claim.

## The tool (output shape; ".." digits elided)
```
python mcs.py losses.csv --alpha 0.10 --B 1000 --block 5 --drop-cols date
MCS (T_max, circular block bootstrap B=1000 block=5, T=400, alpha=0.1)
model                   mean_loss   p_mcs  in MCS
twin                      1.00...   1.000  YES
best                      1.00...   0.6..  YES
worse                     1.2...    0.0..  no
awful                     2.0...    0.000  no
elimination order: awful (p 0.000), worse (p 0.0..), best (p 0.6..)
MCS = {twin, best}  (2 of 4 models)
python mcs.py --selftest
```
Library: `from mcs import mcs; mcs({"a": [...], "b": [...]}, alpha=0.1, B=1000, block=5, seed=1)` returns rows,
elimination steps and the set. Statistic: T_max on d_i = Lbar_i - mean of survivors, standardised by the
bootstrap SE; MCS p-values are the running max of the elimination-test p-values. Stdlib, B*m*T operations.

## Proof it works (planted worlds, selftest 8/8)
- 4 models on a shared AR(1) loss component: best and a tied twin kept, +0.25 and +1.0 models dropped, worst first.
- 3 identical models, 30 worlds: a model was wrongly dropped in 4/30 (nominal 0.10).
- Running-max rule checked directly; ragged matrices refused.
Planted 4, caught 4: argmax->argmin elimination, flipped bootstrap comparison, running max -> last p,
uncentred d_i.

## Limits
The set is only as good as the losses: in-sample losses make every overfit model look best. With few periods
(T < 100) the set is wide - that is the honest answer. Pairs with sharpe-diff (two strategies), fdr-control
(many tests vs zero), pbo-overfit and deflated-sharpe (selection from many trials), bootstrap-ci.

## Provenance
- skill-foundry dry run 2026-10-16: `model-confidence-set: PASSES ALL GATES` (finder top hit bootstrap-ci norm 0.29 vs 0.6; metaphor BUILD; no collision).
- Concrete use: feed the per-period out-of-sample losses of several blend/forecast variants (one column each) and report the set of variants tied for best instead of the top row; multitest.py's Reality Check/SPA/Romano-Wolf only test against a benchmark.
