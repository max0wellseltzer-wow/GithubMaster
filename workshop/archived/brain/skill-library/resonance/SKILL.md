---
name: resonance
description: Find the dominant period a time series repeats at - the hidden weekly/seasonal/round-trip cycle - via autocorrelation, reporting the repeat length and whether the rhythm is real. Use this whenever Max asks whether a series is periodic, what its cycle length is, if there's a weekly/seasonal/daily pattern, how often something recurs, or wants to detect a feedback loop's round-trip time - and to project the NEXT high/low (peak/trough, crest/trough, next maximum or minimum) of a cyclic or seasonal series, a tide-table forecast ("when's the next high/low?"). Pairs with hurst, changepoint and moire.
---

# resonance

Push a swing at its natural frequency and tiny pushes build into a big arc - every oscillating system has a period at which it accumulates energy. Time series hide the same periods: a weekly cycle in traffic, a seasonal one in sales, the round-trip of a feedback loop. This finds the dominant repeat period by autocorrelation - specifically the first strong peak AFTER the series has gone anti-correlated once, which is the true repeat length (not the trivial high correlation a smooth curve has at tiny lags).

## The tool (ships with this skill)

`resonance.py` - pure stdlib, deterministic, selftest 6/6:

```
from resonance import dominant_period, autocorr
r = dominant_period(series)   # -> {period, strength, has_rhythm, n}
python resonance.py --selftest   # recovers a period-12 wave and a noisy period-7 wave; noise -> no rhythm
```

- **period** is the lag at which the pattern repeats; **strength** is the autocorrelation at that lag; **has_rhythm** is True when the strength clears a floor (so pure noise reports no rhythm).

## Use it well

Feed it enough data to contain several cycles (a period-12 pattern needs well over 12 points). It finds ONE dominant period - for multiple overlapping cycles a full spectral method does more, but this is the honest, dependency-free first look. Having found a period, characterize the regime between repeats with `hurst`, and remember a detected cycle is a hypothesis to confirm forward, not a guarantee it persists.

## Next high / low (merged from next-extreme)

A tide table forecasts the next high and low water from the rhythm, not a model of the ocean. Same for any roughly-periodic series: find the peaks, measure their spacing, project the next crest and trough.

```
from next_extreme import next_extremes, peaks
next_extremes(series)   # -> {period, last_peak, next_peak, next_trough, n_peaks}
python next_extreme.py --selftest   # 6/6
```
Period = MEDIAN peak spacing (robust to one missed peak); next peak = one period past the last, next trough about half a period on. Too few peaks -> `period: None`, never a guess. It assumes the rhythm PERSISTS: a changing period or a regime break (`changepoint`) invalidates it - confirm the period with `dominant_period` first; two cycles drifting against each other -> `moire`.
