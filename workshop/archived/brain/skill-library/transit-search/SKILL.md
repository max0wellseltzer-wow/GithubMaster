---
name: transit-search
description: Find a small periodic box-shaped DIP hidden in a noisy series with the Box Least Squares periodogram astronomers use to find exoplanet transits - period, epoch, duration, depth, signal residue, SNR, plus a shuffled-series false-alarm probability and harmonic aliases. Use this whenever Max suspects a recurring small sag or drawdown (a weekly volume dip, a month-end drawdown, a periodic latency spike inverted, a scheduled-job slowdown) or asks "is there a periodic dip in this?". Pairs with fft-spectrum, seasonality-test and matched-filter.
---

# transit-search

A planet crossing its star dims it by a fraction of a percent for a few hours, once per orbit. That dip is far below the noise in any single night, and it is box-shaped (flat bottom, sharp edges), not a sine - so a Fourier periodogram spreads its power across many harmonics and misses it. Box Least Squares (Kovacs, Zucker & Mazeh 2002, A&A 391, 369) instead folds the light curve at every trial period and slides a box of every trial width across the folded phase, scoring each by the signal residue SR = sqrt(s^2 / (r(1-r))) (s = summed centred flux in the box, r = fraction of points in it; formula from memory - verify). The best period, box start and width ARE the transit's period, epoch and duration, and depth = -s/(r(1-r)).

Trading/engineering job: the same shape is a recurring small sag - Monday volume sagging, a drawdown every options-expiry week, a job that slows every 6 hours. BLS finds it when the per-event dip is buried in noise, as long as it repeats.

## The tool (ships with this skill)

`transit_search.py` - pure stdlib, selftest 7/7 (~3 s):

```
from transit_search import bls
r = bls(y, t=None, pmin=2, pmax=None, qmin=0.02, qmax=0.25, shuffles=50)
r["best"]   # period, epoch, phase_center, duration, depth, sr, snr, n_in, n_events, aliases
r["fap"]    # (1 + #shuffled max-SR >= observed) / (1 + shuffles)
python transit_search.py data.csv --pmax 60 --shuffles 50     # one column y, or two columns t,y
```

- Integer-spaced time (bar index, day number) tries every integer period - exact for calendar cycles. Irregular time uses a frequency grid fine enough that phase drift over the span stays under half the shortest box.
- Dips only: a periodic bump is ignored (negate y to hunt spikes).
- Selftest: a 1.2-sigma weekly sag in a year of noise is found at period 7 on the right weekday with depth within 25% and fap <= 0.05; pure noise is not significant; a periodic bump is not reported; period 12.5 is recovered within 1% on irregular sampling; NaN is rejected.

## Uses and limits

- The fap covers the WHOLE period/box search (max-SR null), so it already pays for the look-elsewhere effect within one call - but not for running many series or many settings; correct across those with fdr-control.
- Shuffling assumes exchangeable noise. Autocorrelated series (volatility clustering, trending volume) make the null too easy - detrend first, or block-shuffle by hand, and say which null you used.
- Harmonics (2P, P/2) score nearly as well; `aliases` lists them. The physically shortest period with full SR is usually the real one.
- A found dip is a description of the past. Any trading use stays paper-only until forward-scored (forward-score / pre-register).
