---
name: monte-carlo-paths
description: Bootstrap thousands of equity paths from a return series (iid or circular moving-block resampling, seeded) and report the distribution of terminal wealth, max drawdown, probability of ruin below a wealth threshold, and time-to-recover percentiles (plus the share of paths that never recover). Use this whenever Max asks "how bad could it get?", "what are the odds I lose half?", "what's the range of outcomes over a year?", wants a drawdown or ruin estimate beyond the single historical path, stress-tests a backtest or sizing choice, or compares two strategies by their spread of outcomes rather than one equity curve. Pairs with drawdown-stats, bootstrap-ci, kelly-sizing, vol-targeting, walk-forward-split and risk-parity.
---

# monte-carlo-paths

A backtest is one path through history, and its max drawdown is one draw from a wide distribution. This tool resamples the returns into many alternative paths of the same length (or any horizon) and reports the full spread: terminal wealth percentiles, max drawdown percentiles, how often wealth touched the ruin line, and how long the worst drawdown on each path took to recover. Block resampling keeps runs of consecutive returns together, so it preserves momentum, mean-reversion and volatility clustering that iid resampling destroys.

## The tool (ships with this skill)

`mc_paths.py` - pure stdlib, selftest 7/7:

```
from mc_paths import simulate, resample, path_stats
simulate(returns, n_paths=2000, horizon=252, method="block", block=20, ruin=0.5, seed=0)
# -> terminal_wealth{p5..p95}, mean_terminal, prob_loss, max_drawdown{p5..p95},
#    prob_ruin, recover_bars_recovered_paths{p5..p95}, share_never_recovered
python mc_paths.py returns.txt --paths 2000 --horizon 252 --method block --block 20 --ruin 0.5 --seed 0
python mc_paths.py --selftest   # P(ruin<0.7) sd1% 0.003 vs sd4% 0.576; AR(1) lag-1 ac 0.598 -> block 0.577, iid 0.004
```

- `method`: `iid` assumes no serial structure. `block` uses circular moving blocks of length `block`. Pick a block length longer than the autocorrelation you care about, roughly 10-40 bars for daily data.
- `ruin`: a wealth level as a fraction of the start (0.5 means "lost half at any point"). Inputs must be simple returns. A return of -100% or worse, an empty series or a non-finite value raises an error.

## Uses and limits

- Resampling can only recombine the past. It cannot produce a crash larger than the worst block in the sample, a regime that never occurred, or a structural break. Read these numbers as a floor on tail risk, not a forecast.
- With iid resampling, a strategy whose returns cluster looks safer than it is. Prefer `block`, and check how sensitive the answer is to the block length.
- A return series that was itself selected (the best of many backtests) carries that selection into every path. Deflate it first with deflated-sharpe or signal-nulls. This is paper-only research: no costs are modeled unless they are already in the returns.
- `time-to-recover` is measured on each path's maximum drawdown. Paths still underwater at the horizon are counted in `share_never_recovered`, not dropped.
