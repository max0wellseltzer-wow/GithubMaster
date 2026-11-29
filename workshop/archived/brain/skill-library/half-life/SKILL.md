---
name: half-life
description: Weight things by age using exponential decay - a quantity loses half its value every half-life - and compute how much remains, how much an old item should count, or when a value will fall to a floor. Use this whenever Max wants recency weighting, time-decay of a score/edge/cache freshness, an exponential moving sense of "older counts less", or asks "how much is this still worth given its age?" / "when does this drop below X?". Pairs with stigmergy and erosion/decay reasoning.
---

# half-life

Radioactive decay is the cleanest "older means less" there is: every half-life, half of what remains is gone, forever approaching zero without a hard cutoff. It is the right primitive whenever relevance fades smoothly with age - a trading edge's remaining strength, a cache's freshness, how much weight a stale data point or an old vote deserves. Closed-form and exact, so there's nothing to tune but the half-life itself.

## The tool (ships with this skill)

`half_life.py` - pure stdlib, deterministic, selftest 6/6:

```
from half_life import remaining, decay_weight, time_to_floor, weighted_mean
decay_weight(age, half_life)             # 1 at age 0, 0.5 at one half-life, ...
remaining(value, age, half_life)         # value * decay_weight
time_to_floor(value, half_life, floor)   # how long until value decays to floor
weighted_mean(points, now, half_life)    # recency-weighted average of (time, value) points
python half_life.py --selftest
```

## Choosing the half-life

The half-life IS the knob: a short one means the past is forgotten quickly (weight shifts to the newest data fast), a long one means old observations keep mattering. Pick it from the timescale over which the thing you're weighting actually goes stale (a fast-rotating signal wants a short half-life; a slow structural edge a long one). Use `weighted_mean` for a recency-biased average, `time_to_floor` to answer "when should I refresh / retire this?". For discrete usage-driven decay with reinforcement instead of pure age, see `stigmergy`.
