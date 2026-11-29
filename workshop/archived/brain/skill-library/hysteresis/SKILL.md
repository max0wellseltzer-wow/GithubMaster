---
name: hysteresis
description: A two-threshold latch whose state depends on history - it turns ON above a high threshold and OFF below a lower one, holding its state in between so a noisy signal near one threshold cannot chatter. Use this whenever Max wants to debounce a flapping signal/alert, add a dead-band so something doesn't toggle rapidly near a boundary, make an on/off decision that resists noise, or asks to "stop this from flip-flopping". Pairs with supersaturation and changepoint.
---

# hysteresis

A thermostat set to 20C doesn't switch the heater on and off every time the temperature wobbles by 0.1 - it turns on below 19 and off above 21, and that gap is hysteresis. The state depends on which way you came, not just the current value, and the payoff is no chatter: a signal hovering near a single threshold can't make the output flap. It's the fix for a flapping alert, a toggling UI state, or any on/off decision made on a noisy input.

## The tool (ships with this skill)

`hysteresis.py` - pure stdlib, deterministic, selftest 6/6:

```
from hysteresis import HysteresisGate, run
g = HysteresisGate(low=3, high=7)     # ON only above 7, OFF only below 3, holds in between
g.update(x)                           # -> current bool state
python hysteresis.py --selftest
```

- The `[low, high]` band is the dead zone - pick it wider than the noise amplitude so the input can't rattle across it.

## When to reach for it

Debouncing an alert that fires and clears repeatedly as a metric jitters across a limit; a mode switch that must not thrash; any "on/off with a buffer zone" rule. The same input value legitimately gives different output depending on recent history - that path-dependence is the feature, not a bug. For detecting a quantity building past a threshold toward a sudden release (rather than latching on/off), see `supersaturation`; for locating a genuine one-time level shift, `changepoint`.
