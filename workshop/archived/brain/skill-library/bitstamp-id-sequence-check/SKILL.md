---
name: bitstamp-id-sequence-check
description: Checks that trade ids on the Bitstamp tape are consecutive, so lost messages show up as id gaps. Use this whenever bars are built from the Bitstamp trades.
---

# bitstamp-id-sequence-check

1. Read how trade ids are carried with `grep -n -i "id" tv-harvest/harvest/trade_bars.py`, which prints every line that touches an id.
2. Extract the ids from one hour and sort them by exchange time.
3. Count gaps and duplicates in the id sequence.
4. Rebuild the hour's volume with and without gap-adjacent bars, then print the change.

Parents: toctou-append-audit (sequence races and gaps in append-only logs) x declared-count x VERIFY-second-independent-route

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
