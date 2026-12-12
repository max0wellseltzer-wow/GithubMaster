---
name: homeostasis
description: Hold a target value against disturbance with a PI feedback controller - the proportional term reacts to the current error and the integral term erases the steady offset a constant disturbance would leave. Use this whenever Max wants to auto-tune a rate/throttle/worker-count/temperature toward a setpoint, build a controller that corrects drift, keep a quantity steady despite a persistent push, or asks "how do I make X track a target automatically?". Pairs with hysteresis and osmosis.
---

# homeostasis

Your body holds 37C against a cold wind by sensing the error and acting to cancel it - negative feedback, the most useful control idea there is. A PI controller is the engineering form: the Proportional term pushes in proportion to how far off you are right now, and the Integral term accumulates past error so a constant disturbance (which plain proportional control would leave a permanent offset under) gets fully cancelled.

## The tool (ships with this skill)

`homeostasis.py` - pure stdlib, deterministic, selftest 6/6:

```
from homeostasis import PI, simulate
c = PI(setpoint=10, kp=0.5, ki=0.05)
u = c.step(measurement)              # control output to apply
simulate(10, kp=0.5, ki=0.05, disturbance=-0.4)   # see it converge and reject the push
python homeostasis.py --selftest     # PI drives the error to 0.000 even under a constant disturbance
```

- **kp** sets responsiveness (too high oscillates); **ki** erases steady offset (too high also oscillates / winds up). Start small and raise until it's quick but stable.

## Where it fits

Auto-adjusting a throttle, a request rate, a worker-pool size, a price, or any actuator toward a measured target and holding it there as conditions push back. The selftest shows the key lesson: proportional-only leaves a standing offset under a steady disturbance; the integral term is what finally nails the setpoint. For a non-continuous "on/off with a buffer" decision instead of smooth correction, use `hysteresis`; for equalizing a quantity across compartments, `osmosis`.
