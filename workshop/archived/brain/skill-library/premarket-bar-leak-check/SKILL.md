---
name: premarket-bar-leak-check
description: Checks that regular-hours statistics do not include premarket or after-hours minutes from sources that mix them. Use this whenever minute data comes from Yahoo.
---

# premarket-bar-leak-check

1. Run `grep -nEi "includePrePost|prepost|interval|range" tv-harvest/harvest/yahoo_intraday.py` from the repo root. It prints the session flags the Yahoo loader requests.
2. For one day, print the first and last bar times and the bar count.
3. Compare these to the regular session length and flag any day that extends beyond it.
4. Count symbols with extended-hours bars and say which loaders filter them.

Parents: data-hygiene (trusted source checks) x interval-merge (covered length in a window) x HONESTY-fail-first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
