---
name: titration
description: Find the input level where a monotone response crosses a target - the tipping dose/load/price - by efficient binary search over a bracket, rejecting a target that isn't bracketed. Use this whenever Max wants the minimum effective dose, the breaking load, the price that tips demand, the threshold parameter where behavior flips, or asks "at what level does X start/stop happening?". Pairs with changepoint and bisect-style search.
---

# titration

A chemist adds reagent drop by drop and nothing visible happens - until, at the equivalence point, one more drop flips the indicator. The general move is a search for the THRESHOLD input: the dose, load, or parameter at which a monotone response crosses a target - the minimum effective dose, the breaking load, the price that tips demand, the setting where behavior changes. If the response is monotone over a bracket, binary search finds that crossing fast.

## The tool (ships with this skill)

`titration.py` - pure stdlib (bisection), deterministic, selftest 6/6:

```
from titration import find_threshold
find_threshold(response_fn, lo, hi, target, tol=1e-6)
# -> {found, threshold, iters}
python titration.py --selftest   # finds a step's location, a sigmoid's half-max, a linear crossing
```

- `response` must be monotone over `[lo, hi]` and the target must be bracketed (response(lo) and response(hi) straddle it); works for increasing or decreasing responses. An unbracketed target is rejected, not guessed.

## Uses

Finding the critical input where a system flips (minimum effective dose, breaking point, the price elasticity tips, the load where latency crosses an SLA, the threshold parameter that changes a regime). It actively SEARCHES for the input where a response crosses a target; `changepoint` instead finds where a GIVEN series already shifted. Requires monotonicity over the bracket - if the response is non-monotone, bracket a region where it is, or scan first.
