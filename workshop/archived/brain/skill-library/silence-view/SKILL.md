---
name: silence-view
description: Finds actors or sources whose activity counts dropped to zero after being active and reports when each went silent and the Poisson chance of a silence that long. Use this whenever Max watches feeds, posters or traders and wants to know who stopped talking. Pairs with dead-lane-check, changepoint, feed-harvest and pov-core.
---

# silence-view

An **around** lens: it looks at the absence of activity instead of the activity. A dashboard of counts highlights who is loud. This lens lists the actors that went quiet. For each one it gives the last active period and the length of the zero run, and checks the silence against the actor's own earlier rate. The chance of that many zero periods by luck is exp(-rate x run). A small chance means a real stop, not a lull.

## The tool (ships with this skill)

`silence_view.py`: pure stdlib on top of pov-core. Selftest 6/6.

```
python silence_view.py <counts.csv|items.json|series> [--opt min_run=2] [--json]
python silence_view.py --selftest
from silence_view import apply; apply([{"feed": "halts", "w1": 9, "w2": 11, "w3": 0, "w4": 0}, ...])
```

Input: one row per actor, with a name column and one count column per period in time order. A plain series counts as one actor.

Example (planted feeds from the selftest):

```
[silence-view] (items) 2 of 4 actors went silent (1 beyond luck at p<0.05); 1 never active
  - halts went silent after period w3 (rate 10/period), 3 zero periods since; chance by luck 9.4e-14 - a real stop
```

## Uses and limits

- It assumes Poisson counts at a constant earlier rate. Bursty or seasonal sources (weekends, market holidays) show false silences, so drop the closed periods first.
- It only sees silence at the end of the record. For a gap in the middle, use changepoint.
- Periods must already be in time order. The lens does not parse dates.
