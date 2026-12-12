---
name: busted-trade-print-hunt
description: Finds one-bar price spikes that vanish on a second source, the signature of a busted or erroneous print. Use this whenever a high or low sets a stop or a target in a backtest.
---

# busted-trade-print-hunt

1. List bars whose high is more than ten range-medians above the next bar's high.
2. Look the same bar up in a second source file.
3. Mark the print BUSTED-LIKELY if the second source's high is within the neighbour range.
4. Rerun a stop-loss test with the busted highs clipped; report the change.

Parents: smell-test (implausible markers) x convolve-signals (second feed consensus) x TWO-GATES-VERIFY-then-NOVELTY

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.
