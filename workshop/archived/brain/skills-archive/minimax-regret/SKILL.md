---
name: minimax-regret
description: Choose among actions (strategy configs, lookbacks, lanes) when you do not know which scenario (regime, month, market) you will get - from a payoff matrix of actions by scenarios print the regret table and the choice under minimax-regret, maximin, maximax, expected value (uniform or weighted) and Hurwicz side by side, name dominated actions, and say ROBUST when minimax-regret, maximin and expected agree or SPLIT when the choice depends on your attitude to the unknown scenario. Use this whenever Max picks a parameter or strategy from a per-period or per-regime results table, asks which config is safest across regimes, when a backtest winner is chosen by its best period, or before promoting one variant of several.
---
# minimax-regret

## The problem
[IMAGINED] Game theory has several rules for choosing under uncertainty and they disagree; Savage's minimax regret
picks the action you will least regret whatever happens. [REAL] Picking the backtest winner is the maximax or
expected-value rule applied silently, and the trend edge's value is drawdown control (autotrade-strategy-state), i.e.
the worst case. First run (2026-10-16) on local BTCUSDT 1h data, Apr-Sep 2026, long-or-flat SMA filters (24 to 336
hours, 5 bp per switch) and buy-and-hold, monthly log returns in percent: expected value and maximax pick
buy-and-hold (mean +3.36%/month, but -22.85% in June); maximin picks sma168 (worst month -3.05%); minimax regret picks
sma336 (worst regret 9.75 points); sma48 is dominated by sma168. Verdict SPLIT - so the choice must state its rule.
One asset, six months: an illustration, not an edge claim.

## Procedure
1. Build the matrix: one row per action, one column per scenario (period or regime), payoff higher-is-better (or
   `--cost`). Use out-of-sample periods if the actions were tuned.
2. Run; read the five choices and the dominated list. Drop dominated actions.
3. ROBUST: the choice does not depend on the rule. SPLIT: write down which rule you use and why (risk budget, regime
   probabilities via `--weights`), next to the chosen action.

## Tool
```
python minimax_regret.py _work\btc_payoffs.csv
  minimax-regret  sma336    (regret 9.745)
  maximin         sma168    (score -3.052)
  maximax         buy_and_hold   (score 22.28)
  expected        buy_and_hold   (score 3.358)
  DOMINATED       sma48 (by sma168)
  VERDICT SPLIT
python minimax_regret.py payoffs.csv --weights 0.2,0.2,0.2,0.2,0.1,0.1 --alpha 0.3
python minimax_regret.py costs.csv --cost
python minimax_regret.py --selftest      # 15 PASS lines
```
Exit 0 ROBUST, 1 SPLIT, 2 bad arguments.

## Proof
Selftest 15/15. Planted 7, caught 7 (`_work/p_regret.json`: regret sign, worst vs total regret, weights, cost flip,
strict dominance, the ROBUST rule, weight validation).

## Provenance
skill-foundry dry run 2026-10-16: `minimax-regret: PASSES ALL GATES (dry run - nothing created)` (top finder hit
restriction-matrix norm 0.12). metaphor-to-algorithm: `BUILD (no skill covers >= 50% of the algorithm query)`;
closest self-attacking-referee (coverage 0.19) - unrelated; veil-of-ignorance (live) reports maximin and mean on
normalised columns but not regret, dominance or the ROBUST/SPLIT verdict. OUT THERE extra: pitch [IMAGINED],
mechanism and BTC matrix [REAL] (`_work/btc_payoffs.py` builds it from local Binance Vision zips).

Pairs with regime-split, veil-of-ignorance, winners-curse and drawdown-stats.
