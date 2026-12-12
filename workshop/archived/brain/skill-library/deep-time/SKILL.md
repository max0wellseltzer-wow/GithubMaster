---
name: deep-time
description: Reports what fraction of the available history the current window covers and how many regimes came before it, by splitting the full series at mean or volatility shifts and placing the window among them. Use this whenever Max judges a strategy or a market from the last few months of data. Pairs with pov-core, changepoint, regime-split and lindy.
---

# deep-time

A **time / scale** lens that places the recent past in the whole record. The full history's steps are split into regimes by binary segmentation on a Gaussian mean-plus-variance cost (penalty 4 ln n, minimum regime length max(5, n/20)). The current window (the last `window` bars, default a tenth) is then placed among them. The lens reports the window's share of history, how many regimes ended before it began, how many earlier regimes had similar volatility, and the window's volatility as a multiple of the long run.

## The tool (ships with this skill)

`deep_time.py` - pure stdlib on pov-core, selftest 7/7, O(n) per split via prefix sums. Reads `series`.

```
python deep_time.py prices.csv --opt window=60
python deep_time.py --selftest
```
```
from deep_time import apply, segment    # stats: coverage, regimes, before, window_regimes, vol_ratio
```
Example (planted calm / wild / calm series): `WINDOW last 50 bars = 11.1% of 450; it spans 1 regime(s); 2 regime(s) came before, 1 of them with similar volatility; window sd 0.987 vs full 2.26 (x0.44)`

## Uses and limits

- Use it before trusting a recent backtest window, a "markets are calm now" read, or a 3-month track record.
- A positive series that more than doubled is segmented on log steps, so a price's dollar scale does not create fake regimes. On BTCUSDT daily closes (3332 bars) a 90-bar window sees 2.7% of history and 1 of 3 regimes, with volatility at x0.57 the long run.
- It finds level and volatility shifts in steps only. Regimes that differ in correlation or autocorrelation are invisible. hmm-regimes and regime-split go further.
- Short series give few or no splits. One regime on 24 bars means too little data, not stability.
- Paper-only.
