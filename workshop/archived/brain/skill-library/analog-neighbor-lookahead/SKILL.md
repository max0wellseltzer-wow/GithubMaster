---
name: analog-neighbor-lookahead
description: Checks that historical analogs found for a stock use only data before the matching date and not the neighbor's later bars. Use this whenever an analog is used for a forecast.
---

# analog-neighbor-lookahead

1. Find how neighbors and outcomes are chosen with `grep -n -i -E "shift|iloc|loc\[|asof|as_of|future|outcome" tv-screener/screener/analogs.py`, which prints each selection line.
2. Pick an analog date and list the bars the neighbor's outcome uses.
3. Verify those bars end before the query's as-of date.
4. Plant a future bar in a temporary copy and confirm the check catches it.

Parents: walk-forward-split (splits that cannot leak) x time-loop-self-consistency (regenerate and diff) x HONESTY-fail-first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
