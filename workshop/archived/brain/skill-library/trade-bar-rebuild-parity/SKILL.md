---
name: trade-bar-rebuild-parity
description: Rebuilds a few hours of bars from the raw trade tape and diffs them against the stored Kraken OHLCVT bars. Use this whenever a stored bar is doubted.
---

# trade-bar-rebuild-parity

1. Run `grep -nE "^def |^class |accuracy|ACCURACY" tv-harvest/harvest/trade_bars.py` from the repo root. It prints the accuracy rules and the bar builder entry point.
2. Choose one pair and one hour that have both a tape segment and a stored bar.
3. Build the bar from trades and compare open, high, low, close and volume.
4. Print the max absolute and relative difference per field and the first diverging bar.

Parents: indicator-parity (bar by bar parity certificate) x time-loop-self-consistency (regenerate and diff) x TWO-GATES-second-independent-route

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
