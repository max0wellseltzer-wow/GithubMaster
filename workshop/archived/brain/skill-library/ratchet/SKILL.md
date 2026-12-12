---
name: ratchet
description: Enforce that a value only ever moves one direction - accept advances, reject (and count) any regression - keeping a high-water or low-water mark. Use this whenever Max needs a monotonic guarantee - a version/sequence number that must not go backward, a high-water mark, a monotonic clock/counter, a migration or decision level that only advances, or asks to "make sure this never decreases". Pairs with conserve-check and entanglement.
---

# ratchet

A ratchet's pawl lets the wheel turn one way and locks against the other - progress accumulates and never slips back. A lot of state must behave exactly so, and a regression in it is a bug you want caught at the moment it's attempted, not discovered later: a version number, a high-water mark, a monotonic timestamp, a decision counter, a schema-migration level. This accepts moves in the allowed direction and rejects (and counts) any attempt to go backward.

## The tool (ships with this skill)

`ratchet.py` - pure stdlib, deterministic, selftest 6/6:

```
from ratchet import Ratchet
r = Ratchet(direction="up")      # or "down"
r.advance(x)                     # True if it moved forward, False (and counted) if it was a regression
r.value, r.rejected              # the held mark and how many regressions were blocked
python ratchet.py --selftest
```

- "up" keeps the maximum (strictly increasing); "down" keeps the minimum. An equal value is not forward, so it is rejected (strict monotonicity).

## Uses

Guarding a version/sequence number against going backward, maintaining a high-water mark (max latency, peak load), a monotonic logical clock, a migration level that may only advance - and surfacing the attempted regressions (`rejected`) as a signal that something upstream is out of order. `ratchet` enforces monotonic motion of ONE value; `entanglement`'s `ordered` relation enforces an ordering BETWEEN two values; `conserve-check` enforces that a quantity does not change at all across a transform.
