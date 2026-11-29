---
name: aperture-sweep
description: Sweep a rolling window size continuously over a series and report where a statistic's conclusion (mean return sign, trend vs reversion) flips. Use this whenever Max picks a lookback window and wants to know whether the verdict depends on it. Pairs with pinhole, zoom-ladder and deflated-sharpe.
---

# aperture-sweep

A FOCUS lens of the point-of-view family (engine: pov-core). Every lookback is an aperture choice. This lens tries every window size from the smallest to the full length and records the verdict of one statistic at the last bar. The statistic is `momentum` (sign of the trailing w-bar move), `trend` (last price above or below its w-bar mean) or `autocorr` (sign of lag-1 autocorrelation of the last w steps, trending vs reverting). It reports the runs of window sizes that agree, the flip points, and the share of window sizes that back the majority verdict.

## The tool (ships with this skill)

```
python aperture_sweep.py --selftest
python aperture_sweep.py <file|series> [--opt stat=momentum|trend|autocorr] [--json]
```
```python
from aperture_sweep import apply
v = apply(closes, stat="trend"); v["stats"]["flips"], v["stats"]["agreement"]
```
Example: `[aperture-sweep] (series) momentum: 1 flips across windows 1..23, first at w=2`

## Uses and limits

- It reports the verdict at the last bar only. It is not a backtest across time; use walk-forward-split for that.
- Choosing the window that agrees with you after seeing this sweep is selection. Report the agreement share, per the finders discipline.
- Trading series: paper-only research.
