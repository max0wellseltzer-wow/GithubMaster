---
name: ic-decay
description: Measure how well a signal ranks future returns (Spearman rank IC) at horizons 1..H - time-series IC for one asset or cross-sectional IC per date averaged over dates - and read the peak horizon and the IC half-life, with strictly-future forward returns, Newey-West t-stats for overlapping horizons, a non-overlapping sampling option and a look-ahead smell test. Use this whenever Max has a signal or factor and asks "does it predict returns?", "how long does the edge last?", "what holding period fits this signal?", "how fast does it decay?", ranks a universe by a score, or sees an IC or hit rate that looks too good (paper-only research). Pairs with signal-nulls, hac-regression, walk-forward-split, triple-barrier, deflated-sharpe and market-impact.
---

# ic-decay

The information coefficient (IC) is the rank correlation between what a signal said at time t and what the price did afterwards. An IC of 0.05 is already useful; 0.3 almost always means the signal saw the future. The decay curve tells you how long the information lasts: plot IC against horizon, find the peak, and find where it falls to half. That half-life is roughly the holding period the signal supports. Rebalancing much faster than that pays costs for nothing, and holding much longer dilutes the edge.

## The tool (ships with this skill)

`ic_decay.py` - pure stdlib, selftest 8/8:

```
from ic_decay import ts_ic_curve, cs_ic_curve, causality_check, spearman, forward_returns
ts_ic_curve(signal, returns, H=10, kind="marginal")             # one asset
cs_ic_curve(signal_panel, returns_panel, H=5, nonoverlap=True)   # panel[t][asset]
causality_check(signal, returns)                                 # look-ahead smell test
python ic_decay.py --selftest
python ic_decay.py --csv data.csv --signal SIG --ret RET --H 10 [--marginal] [--nonoverlap]
# planted decay phi=0.8 -> IC 0.220, 0.179, 0.147, ... half-life 4.56 (theory 4.11); planted leak flagged (IC 1.000)
```

- Alignment: `signal[t]` is known at the close of bar t, and `returns[t]` is bar t's own return. Forward returns use bars t+1..t+h only. If your signal is computed from bar t+1's data, shift it before you call the tool.
- `kind="cumulative"` (the default) uses the sum of returns t+1..t+h, which answers "what does holding h bars earn?". `kind="marginal"` uses the return of bar t+h alone, which gives the cleanest decay curve and half-life.
- With overlapping cumulative horizons (h>1), neighbouring dates share h-1 bars, so their ICs are NOT independent and the naive t-stat is overstated. Read `t_nw` (Newey-West, h-1 lags), or pass `nonoverlap=True` to sample every h-th date.
- `causality_check` flags `implausible` when the next-bar |IC| is above 0.3. It also flags `collapses_on_delay` when a strong IC vanishes once you act one bar late. That second flag is a prompt to inspect the code, not a verdict.
- The half-life is interpolated after the peak. It comes back None when the IC never falls to half within H, and a sign flip counts as fully decayed.

## Uses and limits

Use it to choose a holding period, to compare signals on equal terms, and to catch alignment bugs before they become a backtest. An IC is a correlation, not a profit. It ignores costs (run `market-impact`), position sizing and the tails. The t-stats assume roughly stationary IC, so check stability across regimes with `walk-forward-split` and against shuffled or random signals with `signal-nulls`. If you tried many signals or horizons, the best IC is selection-biased, so deflate it (`deflated-sharpe`). Daily cross-sections need enough assets (`min_assets`, default 5) or the per-date ICs are mostly noise. Paper-only research.
