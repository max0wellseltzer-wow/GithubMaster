---
name: funding-window-rolloff-guard
description: Warns before the roughly one-year Kraken funding window drops old rates that were never stored. Use this whenever a funding analysis needs history older than the endpoint serves.
---

# funding-window-rolloff-guard

1. Run `grep -n -A8 "MEASURED" tv-harvest/harvest/kraken_funding.py` from the repo root, which prints the MEASURED paragraph on depth and paging.
2. From that paragraph take the window length, then find the oldest stored timestamp per symbol and compute the days until the endpoint stops serving it.
3. List the symbols whose stored history is the only copy of the period that is about to drop.
4. Hand Max the list. Do not schedule or run a pull yourself.

Parents: harvest-ceilings (measure the real cap) x feed-poller-add (follow the source's own refresh hints) x HONESTY-no-numbers-from-memory

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
