---
name: timeframe-ladder
description: Rerun one close-series signal at 1h, 4h, 1d and 1w bars resampled from the finest series and score scale invariance by sign agreement of the edge and the per-interval rank IC with the forward return, paper-only research. Use this whenever Max asks whether a signal or trend edge holds across bar sizes. Pairs with ic-decay and signal-nulls.
---

# timeframe-ladder

Mined evidence: memory `autotrade-strategy-state.md` calls trend-following drawdown control the one real, "regime-invariant" edge. Scale is the other invariance worth testing. If an edge exists on 1h bars but flips sign on daily bars, it is a property of one bar size, not of trends.

## The tool (ships with this skill)

`tf_ladder.py` - pure stdlib, selftest 8/8. It imports `rank-stats` (Spearman).

```
from tf_ladder import ladder, resample, load_binance_dir
python tf_ladder.py --binance C:/Autotrade/data/binance/BTCUSDT/1h --signal mom:20 [--rungs 1h,4h,1d,1w] [--h 1] [--since 2020-01-01]
python tf_ladder.py --csv closes.csv --signal path/to/sig.py:fn      # fn(closes) -> list, None while undefined
python tf_ladder.py --selftest
```

How it works:
- **Resampling.** It resamples to the last close per UTC bucket. Weeks start Monday 00:00. Partial buckets are dropped.
- **Signal.** It runs the same function on every rung, with the same bar-count parameters.
- **Per rung:** rank IC (signal vs the next-h-bar return), a rough `z = IC*sqrt(n-1)`, and the edge (mean sign(signal) × forward return, no costs).
- **Score:** the share of rungs whose IC sign agrees with the majority, the same for the edge sign, and whether |z| > 2 on every rung.
- **Built-in signals:** `mom:N`, `rev:N`, `smacross:F,S`, or any `module:function` / `file.py:function`.

Real run (2026-10-16) on Binance BTCUSDT 1h zips, 2017-08 to 2026-09 (79,837 bars), `mom:20`:

| Rung | Rank IC | z |
|---|---|---|
| 1h | -0.017 | -4.9 |
| 4h | -0.001 | -0.1 |
| 1d | +0.018 | +1.0 |
| 1w | -0.017 | -0.3 |

- IC sign agreement is 75%. The edge sign agrees on 100% of rungs, but that is BTC's upward drift showing through a mostly-long sign rule.
- Reading: short-horizon 20-bar momentum is not scale-invariant on BTC. The only significant rung (1h) is mildly mean-reverting.

## Uses and limits

- Paper-only research.
- The edge column carries the market's drift. Read IC for skill, edge for "would sign-trading have made money".
- z assumes iid bars. Use `ic-decay` (Newey-West) or `signal-nulls` before believing a single rung.
- The same bar-count lookback means a different calendar lookback on each rung. That is the point: a true trend property should survive it. Run calendar-matched lookbacks separately if needed.
- About 4 s on 80k hourly bars.
