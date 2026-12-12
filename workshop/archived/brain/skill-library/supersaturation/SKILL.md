---
name: supersaturation
description: Detect a quantity held past its stable threshold - a metastable, "primed" state building quietly toward a sudden release - and tell you a release is imminent only once both excess AND a trigger are present. Use this whenever Max watches a backlog/pressure/risk/queue accumulate past a safe level and wants an early warning before it discharges all at once, wants to measure how far past a threshold something sits, or asks "how overdue / over capacity is this, and what sets it off?". A forward-looking precursor. Pairs with changepoint and autocatalysis.
---

# supersaturation

A carefully cooled solution can hold far more dissolved than equilibrium allows - it sits calm in a metastable state until one seed crystal triggers sudden, total crystallization. Backlogs, pressures, and risks do the same: they accumulate quietly past a safe threshold and then discharge all at once when something nucleates. Unlike an after-the-fact detector, this is a PRECURSOR - it flags the primed "supersaturated" zone before the release, so you get warning while the system still looks calm.

## The tool (ships with this skill)

`supersaturation.py` - pure stdlib, deterministic, selftest 6/6:

```
from supersaturation import state, will_release
state(12, 10)                 # {ratio: 1.2, zone: supersaturated, primed: True, excess: 2.0}
will_release(12, 10, nucleation=True)   # True only with BOTH excess and a trigger
python supersaturation.py --selftest
```

- **state** gives the supersaturation ratio (level/threshold), the zone (under / saturated / supersaturated), and `primed` (metastable, overdue for release).
- **will_release** fires only when the system is over threshold AND a nucleation trigger is present - excess alone keeps building quietly; a trigger below threshold does nothing.

## How to use it as an early warning

Set the threshold at the safe capacity (queue depth, backlog size, risk budget, pressure). A rising `ratio` past 1 is your lead time - the system is primed and a single trigger will discharge it, so act during the metastable window rather than after. `supersaturation` is the forward-looking precursor; `changepoint` detects the shift after it happens, and `autocatalysis` tells you whether the thing filling the vessel is doing so at an accelerating (runaway) rate - together they cover building-up, bursting, and the jump itself.
