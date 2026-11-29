---
name: funding-versus-next-day-rank
description: Scores whether Kraken funding at day close ranks the next day's perpetual returns, across horizons. Use this whenever a funding-as-signal idea appears.
---

# funding-versus-next-day-rank

1. Run `grep -nE "^def |funding" tv-harvest/harvest/kraken_funding.py | head -40` from the repo root. It shows the functions and funding fields that produce daily funding by symbol. Pair that with daily closes from the OHLCVT cache.
2. Compute the cross-sectional rank IC of funding against returns at horizons 1 to 5 days.
3. Put a Newey-West t on the mean IC.
4. Label the result S2 at best and name the forward test that would decide it.

Parents: ic-decay (rank IC at horizons) x hac-forward (Newey-West t on overlapping outcomes) x GRADES-S2-name-cheap-decider

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
