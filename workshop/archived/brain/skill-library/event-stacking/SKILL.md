---
name: event-stacking
description: Stack many faint events to reveal their common response, the way astronomers stack faint exposures - an event study that aligns a series (returns, volume, spreads) on every time a signal fired, averages the window before and after, cumulates the response after the event (CAR) with a bootstrap CI over events, and tests it against placebo stacks at random dates from the same series; counts events dropped at the edges and overlapping windows (which contaminate each other). Use this whenever Max asks what happens after a signal fires, whether an indicator's events are followed by a move, how long a reaction lasts, or wants an event study of earnings, halts, spikes or alerts (paper-only research). Pairs with ic-decay, triple-barrier, signal-nulls, fdr-control and dead-lane-check.
---

# event-stacking

A single event is lost in noise. Stack eighty and the noise averages down roughly like 1/√N while any common response stays. The placebo stacks keep this honest: random dates from the same series carry its drift and autocorrelation, so a response has to beat what any eighty dates would show.

## The tool (ships with this skill)

`stacking.py` - pure stdlib, selftest 8/8:

```
from stacking import stack
stack(returns, event_indices, pre=5, post=10, placebos=500, dedupe=False)
# -> {n_events, dropped_edge, overlapping, mean_path, car_path, car, ci95, placebo_p, snr}
```

- The selftest recovers a planted +0.5 standard-deviation response over 3 bars **exactly**: planted CAR minus noise CAR = 1.5. Ten events are far weaker evidence than eighty.
- **Overlap is a real bias.** In the selftest, 160 dense events gave a stacked response well above the true 1.5, because each event's reaction leaks into its neighbours' windows. `dedupe=True` stops a window being counted twice, but it can't remove a dropped event's reaction from the data. When `overlapping` is large, use naturally spaced events or model the overlaps.

## Uses and limits

Before stacking a trading idea, check `dead-lane-check` for its standing verdict. Testing many signals means correcting with `fdr-control`. An event study shows an average response, not a tradable edge: costs (`market-impact`) and out-of-sample evidence (`forward-score`) come after. Paper-only.
