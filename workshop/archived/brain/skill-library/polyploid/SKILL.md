---
name: polyploid
description: Run a computation in several redundant copies and combine them (median or majority vote) so one wrong or crashing copy cannot decide the answer, and all-copies-failed is surfaced rather than returned empty. Use this whenever Max wants redundancy, fault tolerance, an ensemble/vote across implementations, robustness against a flaky dependency or a single bad model, or asks "what if one of these is wrong/crashes?". A reproduction-family skill (polyploidy = multiple genome copies); pairs with signal-fusion and doubt-mind.
---

# polyploid

Many plants carry several complete copies of their genome, and it makes them robust: a fault in one copy is simply outvoted. Do the same with a computation you don't fully trust - run N independent copies (different seeds, different implementations, different data sources), drop the ones that crash, and combine the survivors by median or majority. One wrong or dead copy stops being able to decide the result.

## The tool (ships with this skill)

`polyploid.py` - pure stdlib, deterministic, selftest 6/6:

```
from polyploid import express
r = express([impl_a, impl_b, impl_c], x, combine="median")   # or "majority" for discrete labels
# r = {value, ploidy, survived, failed}
python polyploid.py --selftest
```

- **combine="median"** for numbers (robust to one outlier copy), **"majority"** for discrete votes/labels.
- A crashing copy is dropped, not fatal; but if EVERY copy fails it raises - a silent empty answer is exactly the failure redundancy exists to prevent.

## When it earns its keep

Use it where a single point of failure is costly: a price from one flaky feed (run three feeds, take the median - see also second-source), a model whose one run might be unlucky (run several seeds, vote), a parser that occasionally throws. The cost is N times the work, so reserve it for the steps where being wrong or down is expensive. It is the robustness cousin of signal-fusion: fusion seeks hybrid VIGOR (a better answer), polyploid seeks REDUNDANCY (the same answer, survivable).
