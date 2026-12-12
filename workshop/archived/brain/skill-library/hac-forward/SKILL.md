---
name: hac-forward
description: Score a forward track record on its continuous realised returns with a Newey-West (HAC) t and an honest two-sided p, not just a hit count - sort the record by time, optionally sign each return by the logged prediction's direction, set the lag from the auto rule or the return horizon (overlapping returns need lag >= horizon-1), and report naive t, HAC t, the se inflation, the effective sample size and a verdict, with NAIVE-ONLY when only the naive t clears the bar. Use this whenever Max asks whether a forward record is significant, scores a forward trend or return signal, has overlapping or multi-day forward returns, or a forward hit rate looks good and he wants the money-terms test. Pairs with forward-score, signal-nulls and hac-regression.
---
# hac-forward

Catalogue name: hac-forward (#11, CROSS_POLLINATION #11, signal-nulls x forward-score).

## The problem
The forward lane scores binary hits (forward-pipeline: SPRT on hits, Brier, BH). The one edge that replicated is
trend-following drawdown control (autotrade-strategy-state, 2026-10-07; research-spine 2026-10-13 "trend
replicates on crypto"), and that edge lives in continuous returns, not in hit rates: a trend rule can lose more
often than it wins and still pay. signal-nulls has a Newey-West t (nw_tstat) for backtests and hac-regression runs
HAC OLS, but nothing reads a forward ledger, sorts it by time, signs it by the logged direction and refuses
duplicated steps. Overlapping forward returns (a 20-day return logged daily) make the naive t several times too
big; the demo below is that case.

## Procedure
1. Point the tool at the forward record (JSONL; `--field` names the realised return, `--time-field` the step time).
   For a direction signal whose ledger holds the raw market return, pass `--sign-field value` so each step is
   the return the prediction would have earned.
2. If each logged return spans h steps, pass `--horizon h`; the lag becomes at least h-1.
3. Read the verdict at the bar (default |t| >= 2): EDGE+ / EDGE- on the HAC t, NAIVE-ONLY when the naive t passes
   and the HAC t does not (the autocorrelation was carrying it), NO EDGE otherwise. Quote the HAC t and p, never
   the naive one. If several signals are scored, the family correction still applies (fdr-control).
4. Exit 2 refuses: fewer than `--min-n` points (default 10), a duplicated time, a non-finite return, a constant
   series.

## Tool
```
python hac_forward.py forward.jsonl --field ret [--time-field asof] [--sign-field value] [--horizon 20] [--lag L] [--bar 2] [--json]
  hac-forward: NAIVE-ONLY  (bar |t| >= 2.0)
    n 580  mean 0.0590453  lag 19
    t naive 5.492   t HAC 1.443   p(HAC, two-sided) 0.1491
    HAC se / naive se 3.81   effective n 40.0
python hac_forward.py returns.txt          # one number per line, already in time order
python hac_forward.py --selftest           # 12 PASS lines, SELFTEST OK
```
The demo is 580 overlapping 20-step means of iid noise plus a 0.03 drift (seed 7): naive t 5.5, HAC t 1.4.
Bartlett weights, gamma_k divided by n, lag auto rule floor(4(n/100)^(2/9)). Normal p (large-n); read-only.

## Proof
Selftest 12/12. Planted 8, caught 8 (Bartlett weights dropped, horizon floor on lag dropped, NAIVE-ONLY branch
removed, autocovariance divided by n-k, time sort removed, duplicate refusal removed, lag rule exponent changed,
direction signing replaced by abs).

## Provenance
skill-foundry dry run 2026-10-16: `hac-forward: PASSES ALL GATES (dry run - nothing created)` (top finder hit
signal-nulls norm 0.38). [REAL: unbuilt/CATALOG_JUDGED.md row 11 - "the forward lane scores binary hits only"]

Pairs with forward-score, forward-pipeline, signal-nulls, hac-regression, fdr-control.
