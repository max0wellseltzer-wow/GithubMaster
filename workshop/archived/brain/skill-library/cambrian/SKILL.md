---
name: cambrian
description: Detect a sudden burst of diversification - a step where the arrival rate of NEW distinct types spikes far above baseline - versus steady, undramatic accumulation. Use this whenever Max tracks the count of distinct types/categories/variants over time (error types, product categories, feature flags, dependencies, species) and wants to find when they suddenly proliferated, catch an explosion of new kinds, or asks "when did this start sprawling?". Pairs with changepoint and entropy-meter.
---

# cambrian

For billions of years life stayed simple, then in a geological blink nearly all the major body plans appeared - the Cambrian explosion, a radiation of new KINDS, not just more of the old. Systems do this too: error types, categories, feature variants, or dependencies trickle in for ages and then suddenly explode. Given the running count of distinct types over time, this finds that burst - the moment the arrival rate of new types spikes far above its own baseline.

## The tool (ships with this skill)

`cambrian.py` - pure stdlib, deterministic, selftest 6/6:

```
from cambrian import detect_radiation
r = detect_radiation(distinct_type_counts_over_time)
# r = {burst, burst_steps, peak_step, peak_new, mean_arrival}
python cambrian.py --selftest
```

- Input is the CUMULATIVE count of distinct types at each step; it flags steps where the new-type arrival rate exceeds `z` sds above the mean (default z=2), distinguishing an explosion from a steady trickle.

## Uses

Catching when error-type diversity suddenly blows up (a release introduced many new failure modes), when product/category sprawl took off, when a dependency set exploded, or any proliferation of new kinds. `cambrian` watches the DIVERSITY of types (how many distinct kinds and when they arrived); `entropy-meter` measures how evenly the population is spread across those types right now; `changepoint` finds a shift in a numeric level. Diversification, balance, and level are three different questions - reach for the one you actually mean.
