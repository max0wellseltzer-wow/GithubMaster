---
name: forward-sample-plan
description: States how many forward observations are needed before a signal can be judged, before it starts. Use this whenever a new signal is about to be registered for forward testing.
---

# forward-sample-plan

1. Take the claimed effect from the backtest and shrink it by the deflation from trial-count-ledger.
2. Compute the n needed with the statistical-power skill, inflating for overlap of returns.
3. Convert n into calendar time at the signal's frequency, and check earlier rulings with `grep -n -i "forward" DECISIONS.md | cut -c1-200 | tail -n 10`.
4. Write that duration into the pre-registration before the first log row.

Parents: statistical-power (n for effect) x hac-forward (autocorrelation-aware t) x VERIFY

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
