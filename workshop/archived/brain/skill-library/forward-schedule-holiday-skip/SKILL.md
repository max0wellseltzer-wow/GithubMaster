---
name: forward-schedule-holiday-skip
description: Verifies that scheduled forward runs skip market holidays without leaving silent gaps in the sample. Use this whenever the number of forward days is quoted.
---

# forward-schedule-holiday-skip

1. Run `grep -n -i -E "holiday|weekday|date" tv-forward/forward/schedule.py` to see how run dates are generated.
2. Run `grep -o -E "data_fetched_utc[^T]*" tv-forward/data/forward.chain.jsonl | sort -u` to list the dates present, and list the exchange holidays in the period.
3. Print weekdays that are neither present nor holidays.
4. Report the missing days and what the sample count should be.

Parents: task-register (scheduled task consistency) x interval-merge (gaps) x VERIFY-write-check-run-read

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
