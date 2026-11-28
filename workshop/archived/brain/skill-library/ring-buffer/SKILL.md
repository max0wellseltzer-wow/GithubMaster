---
name: ring-buffer
description: A fixed-size circular buffer plus O(1) streaming rolling-window stats - rolling sum, mean, variance/std (Welford slide update in a shifted frame with periodic exact recompute, so values like 1e9 + noise don't drift) and rolling min/max via monotonic deques, correct during the partial first window. Use this whenever Max wants a moving average, rolling volatility/std, rolling z-score, rolling high/low (Donchian channel, N-bar breakout), last-N-values history, or any "over the last N bars/ticks" statistic on a live stream or a long series where recomputing each window is too slow or a pandas dependency is unwanted. Pairs with welford-stats (whole-stream stats), stream-quantiles (rolling percentiles), lru-cache, drawdown-stats, vol-targeting and hysteresis.
---

# ring-buffer

Rolling statistics recomputed from scratch cost O(window) per tick; naive running-sum updates are O(1) but drift, badly so when values sit on a large offset (prices in the billions of satoshis, epoch timestamps). This tool keeps the last N values in a circular buffer and updates sum/mean/variance in O(1) inside a shifted frame (stats of x - K, with K re-centred whenever it periodically recomputes exactly), and keeps min/max in monotonic deques, so every query is O(1) and matches a brute-force recompute.

## The tool (ships with this skill)

`ring_buffer.py` - pure stdlib, selftest 7/7:

```
from ring_buffer import RingBuffer, RollingStats
rs = RollingStats(window=20)
for px in prices:
    rs.push(px)
    if rs.full: z = (px - rs.mean) / rs.std()      # rolling z-score
rs.sum, rs.mean, rs.variance(ddof=1), rs.std(ddof=0), rs.min, rs.max, len(rs)
rb = RingBuffer(5); evicted = rb.append(x); rb.to_list(); rb[-1]   # oldest -> newest
python ring_buffer.py --selftest
```

- `window` (int >= 1; 0, negatives and non-ints raise ValueError); before the window fills, stats cover the values seen so far.
- `recompute_every` (default `max(window, 1024)` slides; `0` disables): the exact fsum two-pass recompute that bounds drift, amortized O(1).
- `variance(ddof=1)` needs more than `ddof` values; NaN/inf pushes are rejected (one NaN would poison every later window).
- `RingBuffer.append` returns the overwritten oldest item (None while filling), so you can chain buffers.

## Uses and limits

Use it for live indicators on a poller, rolling-vol inputs to vol-targeting, breakout highs/lows, and for long backtests where a pandas rolling window is unavailable or too heavy. Measured in the selftest: max relative error vs brute force about 7e-11 on 25,000 windows, and about 1e-14 variance error after 200,000 updates at 1e9 + N(0,1). Limits: one stream per object (wrap in a dict for many symbols); count-based windows only, not time-based (for "last 5 minutes" with uneven ticks, evict by timestamp yourself); pure Python runs at about 100-200k pushes/sec, so millions of rows still take seconds.
