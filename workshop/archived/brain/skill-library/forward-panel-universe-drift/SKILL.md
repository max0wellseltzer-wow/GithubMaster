---
name: forward-panel-universe-drift
description: Tracks whether the set of symbols scored in the forward panel changes between dates for reasons other than the signal. Use this whenever a forward hit rate is quoted.
---

# forward-panel-universe-drift

1. Run `grep -n -i -E "symbol|universe|asof|as_of" tv-forward/forward/panel.py` to see how the daily panel is assembled.
2. Run `grep -o -E "data_fetched_utc[^T]*" tv-forward/data/forward.chain.jsonl | sort | uniq -c` to count rows per fetch date.
3. Flag dates where the count shifts by more than a few percent and list symbols that entered or left.
4. Recompute the headline on the symbols present throughout.

Parents: founder-effect (earliest data dependence) x entropy-meter (concentration) x STEERING-S1-hunt-the-mismatch

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
