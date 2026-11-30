---
name: lookahead-shift-probe
description: Shifts a signal one bar later and one bar earlier to detect look-ahead. Use this whenever a backtest return looks too smooth.
---

# lookahead-shift-probe

1. Compute the strategy return with the signal lagged by one bar.
2. Compute it with the signal led by one bar.
3. A large return from the lead and a collapse at the lag points to look-ahead.
4. Print all three returns and the rule that uses future data.

Parents: walk-forward-split (no future leakage) x rewind (time asymmetry) x VERIFY

Status: Method only: not yet tested on this project.
