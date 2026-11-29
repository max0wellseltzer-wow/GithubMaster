---
name: rewind
description: Plays a series backwards and tests time asymmetry by comparing the skew of its differences forward and reversed against a shuffle null, to say whether the series rises slowly and falls fast or the reverse. Use this whenever Max asks whether a market crashes down and grinds up, or whether a process is time-reversible. Pairs with pov-core, evt-tail, drawdown-stats and hurst.
---

# rewind

A **time** lens that reverses the arrow. Played backwards, every step changes sign, so a time-reversible process looks the same both ways and its difference skew is near 0. A market that grinds up and crashes down has negative forward skew, and its rewind grinds down and jumps up. The lens reports the skew of 1-, 2- and 4-step differences forward and rewound, and the mean up-run against down-run length. It tests the skew against a seeded sign-flip null that randomises each step's sign and keeps its size. It also names the single largest step and the skew without it, because one bar can carry the whole result.

## The tool (ships with this skill)

`rewind.py` - pure stdlib on pov-core, selftest 7/7. Reads `series`.

```
python rewind.py prices.csv
python rewind.py --selftest
```
```
from rewind import apply, skew, runs        # stats: skew_forward, skew_rewound, p_value, up_run, down_run
```
Example: `TIME-ASYMMETRIC: lag-1 skew forward -2.606, rewound +2.606, sign-flip null p=0.005`

## Uses and limits

- Use it on price or equity curves, drawdown series and queue lengths.
- A positive series that more than doubled is read on log steps (percent-like), so a price's early cheap era does not vanish under its late expensive one. The first finding says which scale was used.
- Real run, BTCUSDT daily closes 2017-2026 (3332 bars): lag-1 log-step skew -0.954, but sign-flip p=0.242, so the crash-down shape is not separable from heavy tails at this test's power.
- Skew is fragile, so always read the "largest single step" line. On short series one crash makes the result.
- The sign-flip null assumes the step sizes are fixed. It tests sign asymmetry, not volatility clustering.
- Paper-only: asymmetry in history is not a trade.
