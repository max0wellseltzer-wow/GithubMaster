---
name: event-time
description: Resamples a series by units of activity instead of clock time - a new bar each time cumulative absolute change crosses a threshold - and compares the step distribution in activity time with clock time. Use this whenever Max asks whether a quiet stretch and a busy stretch should count the same. Pairs with pov-core, triple-barrier, ewma-vol and phase-fold.
---

# event-time

A **time** lens that swaps the clock for an activity meter. The absolute step changes are summed, and a new bar closes every time the sum crosses the threshold (default 3x the mean absolute step). Busy stretches become many short bars and quiet stretches a few long ones. The lens reports how many clock steps each event bar took, the fastest and slowest bars, and how activity splits between the halves of the clock. It also checks whether moves are closer to normal (kurtosis near 3) in activity time than at the matching clock interval.

## The tool (ships with this skill)

`event_time.py` - pure stdlib on pov-core, selftest 7/7. Reads `series`.

```
python event_time.py prices.csv --opt threshold=2.5
python event_time.py --selftest
```
```
from event_time import apply, event_bars, kurtosis   # event_bars(x, thr) -> [(start, end, move)]
```
Example: `[event-time] (series) activity clock: 6 bars, 2x spread in clock length; moves no closer to normal in activity time (kurtosis 3.92 vs 2.71)`

## Uses and limits

- Use it before computing statistics on a series whose busy and quiet periods differ, such as crypto weekends or news days.
- Activity here is |change| of the series itself. For volume or trade-count bars, run it on cumulative volume and map the bar edges back.
- With few bars the kurtosis comparison is noise.
- Paper-only.
