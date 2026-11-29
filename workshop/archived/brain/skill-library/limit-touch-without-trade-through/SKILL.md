---
name: limit-touch-without-trade-through
description: Distinguishes a limit order that only touched a price from one the market traded through, since touches often do not fill. Use this whenever a limit entry is backtested.
---

# limit-touch-without-trade-through

1. Run `grep -n -i -E "limit|low|touch" tv-exec/exec/book.py` to print the lines where a limit is judged filled.
2. Run a case where the low equals the limit exactly and one where it is lower by one tick.
3. Compare the two fills.
4. Report which rule the simulator uses and what share of sampled backtest fills sit on the exact touch.

Parents: bid-ask-trade (both sides recorded, spread charged) x fill-quality (cost beyond the touch) x HONESTY-organization-is-not-verification

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
