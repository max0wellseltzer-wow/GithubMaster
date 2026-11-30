---
name: rebalance-bands
description: Compare rebalancing policies for a multi-asset portfolio on a return matrix - never (buy and hold), calendar every N bars, and threshold bands (absolute or relative drift, trade back to target or only to the band edge) with proportional transaction costs - reporting rebalances, turnover, cost, tracking error vs the always-at-target portfolio, final wealth and max drift, plus a band sweep showing the cost-vs-tracking-error trade-off. Use this whenever Max asks how often to rebalance, "calendar or threshold?", what band width to use, whether rebalancing costs eat the benefit, how far a basket drifts if left alone, or sizes the turnover/cost of holding fixed weights from risk-parity, black-litterman or vol-targeting. Pairs with risk-parity, black-litterman, vol-targeting, market-impact and drawdown-stats.
---

# rebalance-bands

Target weights drift as assets move. Trading back every bar keeps you exactly on target but pays costs every bar; never trading pays nothing but lets the mix wander. Threshold bands trade only when some weight is out of tolerance, and "to edge" trades only far enough to get back inside. This tool runs all of them on the same return matrix and puts the numbers side by side.

## The tool (ships with this skill)

`rebalance.py` - pure stdlib, selftest 8/8:

```
python rebalance.py --selftest
python rebalance.py --csv rets.csv --targets 0.6,0.3,0.1 --cost 0.001 --every 21 \
       --band 0.05 --mode abs --to target --sweep 0,0.01,0.02,0.05,0.1 --periods 252
python rebalance.py --demo --cost 0.002                     # synthetic 3-asset run

from rebalance import simulate, compare, sweep, reference_wealth, buy_and_hold_wealth
simulate(R, [0.5,0.3,0.2], {"kind":"band","band":0.03,"mode":"rel","to":"edge"}, cost=0.001)
# -> {rebalances, turnover, cost, te, final_wealth, max_drift, events, ...}
```

- `R`: rows = time bars, cols = assets, simple returns (> -1). The CSV may have one header row. Ragged rows, targets that are negative or don't sum to 1, a negative band, and calendar every < 1 are all rejected.
- Policies: `never`, `calendar` (`every=N`), and `band` (`band=b`, `mode=abs` means |w-t| > b, `rel` means |w-t| > b*t, `to=target|edge`). An edge move is the shortest step along w -> target that puts every weight back in band, so the weights still sum to 1.
- Turnover is sum |dw| (both sides). Cost is `cost` x turnover x wealth, taken out pro rata, which is a first-order approximation. TE is the stdev of per-bar return differences against the cost-free always-at-target portfolio (`--periods` annualizes it).
- The selftest checks: zero band with zero cost matches continuous rebalancing to 2e-15. Never matches directly computed buy-and-hold. The sweep is monotone in rebalance count and turnover over 10 bands in all 4 mode/to combos. Band 0.03 beat calendar/1 on net wealth at 20bp in 17 of 20 synthetic seeds, not all 20. Each edge move costs no more than the full move, and the path totals were 3.28 vs 5.52. Weights sum to 1 within 2e-16. 6 planted bad inputs are rejected.

## Uses and limits

Use it to pick a band width before committing to fixed weights: read the sweep and find the knee where cost drops a lot while TE rises only a little. It is also useful for sanity-checking how much turnover a backtest really implies. It has limits:
- Monotonicity in band width is an empirical property of these paths, not a theorem. Path dependence can break it on some data, so look at your own sweep.
- Bands do not always win. They beat every-bar rebalancing in most synthetic seeds, not in all of them, because a drifted mix can outperform or underperform the target mix by luck.
- The cost model is linear. Use `market-impact` for size-dependent cost, and taxes, minimum trade sizes and lot rounding are ignored.
- Results are in-sample, so picking "the best band" from one sweep overfits. Treat the sweep as a sensitivity map, not an optimizer.

Paper-only research. Nothing here places orders.
