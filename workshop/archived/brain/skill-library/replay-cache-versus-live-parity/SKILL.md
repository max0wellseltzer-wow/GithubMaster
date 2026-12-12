---
name: replay-cache-versus-live-parity
description: Compares the replay folder's bars with the live folder's bars for the same period to find differences between a replay and the live run. Use this whenever a replayed result is offered as evidence of what live would do.
---

# replay-cache-versus-live-parity

1. List filenames present in both folders with `find tv-screener/data/intraday/replay tv-screener/data/live -type f | sed 's#.*/##' | sort | uniq -d`, which prints the overlapping periods.
2. Compare the OHLCV of matching timestamps in those files.
3. Print the first difference and the count of differing bars.
4. Report which side revised, if the snapshots show it.

Parents: time-loop-self-consistency (rerun and diff) x paper-live-drift (decision by decision comparison) x STEERING-S1-hunt-the-mismatch

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status EMPTY. Job not re-judged since.
