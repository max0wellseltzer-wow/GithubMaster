---
name: crossmatch
description: Match two time-stamped event streams one-to-one the way astronomers cross-match star catalogues - nearest time within a tolerance, best match first, with matched pairs, unmatched events on each side, the lag distribution (median, MAD, 5-95%), ambiguous and duplicate counts, a chance-match level from shifted re-matches, automatic systematic-offset correction, and an as-of join mode. Use this whenever Max compares two feeds' trades, bars, alerts, fills or logs, asks "which events does feed B miss?", "how late is this feed?", "do these two sources agree?", or needs to join events to the latest quote at or before them. Pairs with second-source, lag-audit, time-semantics-contract and data-hygiene.
---

# crossmatch

Two telescopes survey the same sky and produce two catalogues. To use them together, each star in one must be paired with its counterpart in the other: within a match radius, one-to-one, closest pair first. Astronomers then look at the leftovers (sources one survey missed), at the blends (two candidates inside the radius), at the systematic offset between the catalogues (an astrometric shift, measured from the peak of the pair-separation histogram, corrected, then re-matched) and at how many matches would happen by CHANCE, measured by re-matching against a deliberately shifted copy of the catalogue (from memory - verify; Budavari & Szalay 2008 give the Bayesian version this simplifies).

Feeds are catalogues on a time axis. Two vendors' trade prints, our alerts versus the broker's fills, TradingView bars versus Alpaca bars: the same questions apply - which events are missing on each side, how late is one feed, how often is the pairing ambiguous, and how many of the "matches" are just coincidence.

## The tool (ships with this skill)

`crossmatch.py` - pure stdlib, selftest 9/9 (<1 s):

```
from crossmatch import crossmatch, asof
r = crossmatch(times_a, times_b, tol=0.5)                     # floats (epoch seconds, bar index...)
r = crossmatch(times_a, times_b, tol=0.5, estimate_offset=True, max_offset=30)
r["pairs"]            # (i_a, j_b, lag b - a), one-to-one
r["unmatched_a"], r["unmatched_b"], r["median_lag"], r["mad_lag"], r["lag_q05"], r["lag_q95"]
r["ambiguous_a"], r["dup_a"], r["match_frac_a"], r["chance_frac"]
asof(times_a, times_b, tolerance=60)   # each A -> latest B at or before it (or None), lag a - b
python crossmatch.py a.csv b.csv --tol 0.5 --estimate-offset  # first column of each CSV = time
```

- Candidates come from a sorted two-pointer sweep (no all-pairs blow-up); assignment is greedy by distance, so a closer pair always wins over first-come.
- Selftest: a planted 0.35 s feed delay with 10% drops and 15 spurious events is matched exactly (every kept event paired, every dropped/spurious one left over) and the lag recovered to 0.02 s; greedy-by-distance and one-to-one are checked on tiny cases; a 2 s lag gets only chance pairs plain but is fully recovered with offset estimation; independent streams match only at the shifted-chance level; as-of semantics (exact allowed or not, tolerance); duplicate stamps; NaN rejected.

## Uses and limits

- Read `match_frac_a` against `chance_frac`: if they are close, the matching is coincidence and the tolerance is too wide for the event density. A real feed comparison should sit far above chance.
- Greedy one-to-one is not the global optimum (the Hungarian assignment) when events are dense relative to tol; with resolvable events they agree. Shrink tol if `ambiguous_a`/`ambiguous_b` are a large share.
- Chance shifts are non-integer multiples of tol so regular bar grids do not realign; on a perfectly periodic stream, chance is still overstated - say so.
- Timestamps must share a clock and units; convert time zones and exchange vs receive time first (time-semantics-contract). Read-only diagnostics, no trading.
