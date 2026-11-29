---
name: funding-hour-hole-census
description: Lists which hourly Kraken Futures funding rates are missing from the stored history and where the holes sit. Use this whenever a funding study needs an unbroken hourly grid.
---

# funding-hour-hole-census

1. Run `head -n 30 tv-harvest/harvest/kraken_funding.py | grep -n -i -E 'hour|cadence|funding'` to read the stated cadence.
2. Run `find tv-harvest -iname '*funding*' -not -name '*.py' | head -n 5` to pick one stored symbol. Build its hourly grid from first to last timestamp.
3. Print each missing hour with the hours on both sides.
4. Report the missing count against the grid size, and whether any hole falls on a sign flip.

Parents: declared-count (halt unless the count matches) x interval-merge (gaps inside a window) x TRIAGE-no-guessed-definition

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
