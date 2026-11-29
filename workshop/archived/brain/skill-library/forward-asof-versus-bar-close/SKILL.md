---
name: forward-asof-versus-bar-close
description: Checks that each logged forward prediction's as-of time is not earlier than the close of the bar it used, so no bar is read before it ended. Use this whenever a prediction record is audited.
---

# forward-asof-versus-bar-close

1. Run `grep -n -i -E "asof|as_of|close|bars" tv-forward/forward/log.py` to see the fields written per prediction.
2. Run `grep -c bars_ago tv-forward/data/forward.chain.jsonl` to count prediction rows, then compare as-of with the stated bar close on a sample.
3. Count records where the as-of is earlier or equal.
4. Print the violating ids; a count of zero is evidence only if the check itself catches a planted bad row.

Parents: forward-score (anti-backdating at write time) x walk-forward-split (gaps that cannot leak) x HONESTY-fail-first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
