---
name: stop-fill-through-gap
description: Checks that a simulated stop order fills at the gap open when price gaps through it, not at the stop price. Use this whenever a backtest uses stop exits.
---

# stop-fill-through-gap

1. Run `grep -n -i "stop" tv-exec/exec/engine.py tv-exec/exec/book.py` to print every line that decides how a stop is filled.
2. Build a two-bar test where bar two opens below a long's stop.
3. Run it in a scratch copy and read the fill price.
4. If the fill is at the stop and not the open, record the difference as optimism per trade.

Parents: fill-quality (slippage versus the quote) x almgren-chriss (cost of working a size) x VERIFY-cheapest-falsifier-first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
