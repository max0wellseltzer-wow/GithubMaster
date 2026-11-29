---
name: delisting-return-fill-test
description: Measures how a backtest's result moves when delisted stocks get a terminal return of minus thirty percent instead of nothing. Use this whenever a stock-scan result ignores delisted names.
---

# delisting-return-fill-test

1. Run `grep -nE "^def |delist|end" tv-screener/experiments/stock_scan.py | head -40` from the repo root. It shows where the scan builds its window and headline. Then take the scan's output.
2. Identify symbols whose history ends before the scan window ends.
3. Append a terminal return of minus 30 percent, then minus 100 percent, and recompute the headline each time.
4. Print the three headlines. The one assumption stressed is the terminal return.

Parents: reverse-stress-test (start from the disaster) x influence-lens (which observations carry the result) x P3-single-point-of-failure

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status EMPTY. Job not re-judged since.
