---
name: welford-stats
description: Compute exact running count, mean, variance, stdev, min and max in one numerically stable pass with Welford's algorithm, merge accumulators from separate chunks exactly, and track an exponentially weighted (EWMA) mean/variance with a decay alpha. Use this whenever Max wants a running/rolling/streaming average or volatility, stats over a file too big to load, per-worker or per-day stats combined into one total, a variance of prices or timestamps sitting on a big offset (values near 1e9 where sum-of-squares math breaks), a z-score of the latest value against history, or asks "what's the mean and stdev of this stream?". Pairs with kalman-filter, half-life, and reservoir-sample.
---

# welford-stats

The quick formula variance = average of squares minus square of average falls apart when numbers are large and close together: it subtracts two huge nearly equal values and keeps only rounding noise. Welford's method updates the mean and the squared deviations one value at a time, so it stays exact, uses constant memory, and needs one pass. Chunks combine exactly, and an EWMA variant weights recent values more.

## The tool (ships with this skill)

`welford.py` - pure stdlib, selftest 8/8:

```
from welford import Welford, Ewma
w = Welford().update_many(values); w.mean, w.variance, w.sample_stdev, w.min, w.max
total = Welford().merge(w_day1).merge(w_day2)          # equals one pass over both days
e = Ewma(alpha=0.1); e.update(x); e.mean, e.stdev
python welford.py --selftest   # values 1e9+{4,7,13,16}: welford variance 22.5, naive formula 0.0
```

- variance/stdev are population (divide by n); sample_variance/sample_stdev divide by n-1. Empty or n=1 cases raise instead of returning junk; NaN/inf inputs are rejected.
- merge() uses Chan's parallel formula and matches a single pass to float precision.
- Ewma(alpha): alpha in (0, 1] is the weight of the newest value (effective memory ~ 1/alpha values); the first value seeds the mean.

## Uses and limits

Use it for streaming volatility of returns, per-symbol stats over multi-GB tick files, combining per-file or per-process results, latency or fill-price stats, and z-scores of the newest bar against running history. Main caveat: Welford gives whole-history (all values weighted equally) statistics, so for drifting series use Ewma or reset per window; it does not give medians or quantiles (reservoir-sample for that). Unlike kalman-filter, which models a hidden state with noise and dynamics, this is plain descriptive statistics with no model.
