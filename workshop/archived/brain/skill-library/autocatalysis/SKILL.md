---
name: autocatalysis
description: Classify how a series grows - stable, linear, exponential (autocatalytic, with its doubling time), or accelerating (super-linear) - to catch a self-reinforcing runaway while it is still small. Use this whenever Max wants to know if something is growing exponentially vs linearly, detect compounding / a feedback loop / viral spread / a runaway cost, estimate a doubling time, or asks "is this accelerating or steady?". Pairs with half-life (decay) and supersaturation (a building release).
---

# autocatalysis

A reaction whose product speeds its own production doesn't grow steadily - it accelerates, because more output means faster output. Compounding interest, viral spread, a runaway cost, any positive feedback loop shares the signature: the growth RATE itself is growing. Linear growth adds a constant each step; exponential (autocatalytic) growth multiplies by a constant each step; and the danger is that early on exponential looks mild - this names the growth pattern so you catch a runaway before it is large.

## The tool (ships with this skill)

`autocatalysis.py` - pure stdlib, deterministic, selftest 6/6:

```
from autocatalysis import classify_growth
classify_growth(series)   # -> {growth: stable|linear|exponential (autocatalytic)|accelerating|irregular, ...}
python autocatalysis.py --selftest   # exponential is named with its doubling time (~7.27 for ratio 1.1)
```

- **exponential (autocatalytic)** reports the growth `ratio` and the `doubling` time - the headline number for a runaway.
- **linear** reports the slope; **accelerating** flags super-linear (increments themselves rising) even when the ratio isn't constant.

## Why it matters early

The whole point of spotting autocatalysis is to act while the number is still small - a doubling time tells you how long you have. Feed it a clean growth series (de-noise or take a rolling value first; a very noisy series reads as irregular). Pair with `supersaturation` when the concern is a quantity building toward a sudden release, and with `half-life` for the opposite dynamic - something decaying rather than compounding.
