---
name: heat-shimmer
description: Adds small seeded noise to a series many times and lists which features shimmer as unstable, such as the peak bar, the trough bar, the max drawdown, the trend sign and the peak count. Use this whenever Max points at a chart feature and wants to know if it would survive a tiny data revision. Pairs with bootstrap-ci, boundary-view, changepoint and pov-core.
---

# heat-shimmer

A **distort** lens: the view through hot air. A feature you can point at on a chart (the top, the worst drawdown, the number of peaks) may move if the data are revised by a fraction of a typical bar. The lens adds Gaussian noise of 0.25 x a robust step size (1.4826 x MAD of the changes), recomputes seven features on 60 seeded noisy copies, and reports how often each matches the clean value. Below 80% it shimmers.

## The tool (ships with this skill)

`heat_shimmer.py`: pure stdlib on top of pov-core. Selftest 6/6. Seeded, so reruns are identical.

```
python heat_shimmer.py <series.csv|numbers> [--opt scale=0.25] [--opt trials=60] [--json]
python heat_shimmer.py --selftest
from heat_shimmer import apply; apply(series, scale=0.5)
```

Example (pov-core probe series):

```
[heat-shimmer] (series) 3 of 7 features shimmer under noise sd 0.334 (0.25 x step): local-peak count, max-drawdown peak bar, peak bar
  - SHIMMERS local-peak count = 7 holds in 33% of 60 noisy copies
```

## Uses and limits

- The noise is independent per bar. Real revisions cluster on the newest bars (TradingView revises recent bars); use feed-revision-rate for that pattern.
- It tests position and count features, not statistics with intervals; use bootstrap-ci for those.
- Paper-only for prices.
