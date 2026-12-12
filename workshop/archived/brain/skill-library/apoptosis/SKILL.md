---
name: apoptosis
description: Retire a component gracefully once it fails health checks for several checks in a row - tolerating a transient blip (a recovery resets the clock) and removing only sustained ill-health. Use this whenever Max wants to cull sick workers/connections/strategies/feeds without killing them on one bad reading, add a "fail N times in a row before removing" rule, or asks how to drop an unhealthy component safely. Pairs with running-guard and quorum-sense.
---

# apoptosis

Apoptosis is programmed cell death - a damaged or useless cell runs an orderly self-destruct that protects the whole organism, as opposed to necrosis, a messy harmful death. The engineering lesson: don't kill a component on a single bad reading (that's trigger-happy) and don't let a truly dead one linger (that's a leak). Retire it only after SUSTAINED ill health - failing its check several times in a row - and let any recovery reset the clock.

## The tool (ships with this skill)

`apoptosis.py` - pure stdlib, deterministic, selftest 6/6:

```
from apoptosis import HealthTracker
h = HealthTracker(patience=3)
h.check(component, healthy_bool)   # -> "alive" | "ailing" | "apoptosis" | "retired"
python apoptosis.py --selftest
```

- `patience` is how many consecutive failures trigger removal; a healthy check resets the counter, so a transient blip is forgiven.
- The check returns `"apoptosis"` exactly on the removal step, then `"retired"` thereafter.

## Where it fits

Culling a flaky worker from a pool, dropping a connection that keeps erroring, retiring a strategy whose health degraded, pruning a feed that went stale - anywhere "remove it, but not over one hiccup" is the right policy. Tune `patience` to how noisy the health signal is. Pair with `quorum-sense` when the health verdict itself should require agreement from several checks, and with `running-guard` for the inverse caution (don't stop something that's actively, healthily running).
