---
name: bootstrap-ci
description: Put a confidence interval on ANY statistic (mean, median, Sharpe, win rate, drawdown) by resampling - percentile bootstrap for independent data and a circular-block bootstrap for autocorrelated series like returns, where plain resampling understates uncertainty. Use this whenever Max asks how sure we are about a number, wants error bars or a range instead of a point estimate, or needs to know whether a backtest Sharpe/edge is distinguishable from noise. Pairs with signal-nulls, drawdown-stats and kelly-sizing.
---

# bootstrap-ci

A single number from a backtest isn't the answer; it's one draw from a range of possibilities. The bootstrap estimates that range without any formulas: resample the data many times, recompute the statistic each time, and read the interval from the spread. For returns there's a trap. Resampling points one at a time destroys their autocorrelation and makes intervals far too narrow. The block bootstrap resamples contiguous runs instead and gives the honest, wider interval.

## The tool (ships with this skill)

`bootstrap.py` - pure stdlib, seeded, selftest 7/7:

```
from bootstrap import ci, block_ci
ci(data, stat=mean, level=0.95, n_boot=2000, seed=0)          # independent observations
block_ci(returns, stat=my_sharpe, block=20, level=0.95)        # autocorrelated series
python bootstrap.py --selftest   # 56/60 coverage; on AR(0.8) data the block CI is 3.5x wider than iid
```

## Choosing and reading

Use `block_ci` for anything time-ordered, with a block length a bit longer than the autocorrelation lasts (the `resonance`/`hurst` skills help gauge that). If a 95% interval for your edge includes zero, you don't have evidence of an edge, whatever the point estimate says. The bootstrap describes uncertainty INSIDE your sample. It can't fix a biased sample or multiple-testing. For "is this signal real or luck" use `signal-nulls`, and for promotion use `forward-score`.

## n_for_width (inverse, added 2026-10-16)

The same tool run backwards: instead of "how wide is my interval with the data I have?", "how much data do I need for the interval I want?". Use it before collecting or waiting for more forward data, to know whether the wait is days or years.

```
from bootstrap import n_for_width
n_for_width(pilot_sample, target_width=0.2, conf=0.95)   # -> {n, pilot_width, n_pilot, target_width, conf}
```

It bootstraps the pilot's width `w0` on `n0` points, then uses width ~ `w0 * sqrt(n0 / n)`, so `n = ceil(n0 * (w0 / target)^2)`. That scaling holds for root-n statistics on iid data (means, most Sharpe-like ratios); for autocorrelated returns the effective sample is smaller, so read the answer as a floor. A small pilot gives a noisy `w0`, and the error is squared into `n`. The selftest draws a fresh sample of the planned size and checks its width lands within 20% of the target.
