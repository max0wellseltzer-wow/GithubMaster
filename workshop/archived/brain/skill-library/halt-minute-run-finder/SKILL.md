---
name: halt-minute-run-finder
description: Finds runs of zero-volume minutes mid-session in intraday stock files that look like trading halts, and lists them with the reopen bar's range. Use this whenever a halt or limit-up-limit-down event is claimed.
---

# halt-minute-run-finder

1. Run `find tv-screener/data/intraday -type f | head -20` from the repo root. It lists the minute-bar files in the screener's intraday cache. Read minute bars from them.
2. Mark minutes with zero volume inside the regular session and merge adjacent ones into runs of at least 5.
3. Print each run's start, its length, and the first bar after it with its range relative to the day median.
4. Run `grep -nE "^def |suspen" tv-harvest/harvest/sec_actions.py` to find the SEC suspension list, then cross-check the runs against it.

Parents: interval-merge (merge overlapping intervals) x slow-motion (decay after the event) x STEERING-S3-push-to-the-break

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
