---
name: htf-bar-completion-test
description: Verifies that a higher-timeframe value at bar t is the latest completed one, using a planted incomplete bar. Use this whenever 4h or daily values are joined to hourly bars.
---

# htf-bar-completion-test

1. Read the join logic with `grep -n -i -E "def |shift|merge|asof|complete|close" tv-screener/screener/htf.py`, which prints each line that decides which 4h bar is used.
2. Build hourly data where the last 4h bar is incomplete and filled with a sentinel.
3. Run the join and read the 4h value used at each hour.
4. Report any hour that sees the sentinel.

Parents: tolerance-edge (find where the logic flips) x indicator-parity (alignment) x VERIFY-write-check-run-read

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
