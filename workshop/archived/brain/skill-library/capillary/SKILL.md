---
name: capillary
description: Allocate a limited supply across competing demands fairly - meet the smallest needs in full first, then share the remainder equally among the rest, never over-filling anyone or overspending the supply (max-min fair / progressive water-filling). Use this whenever Max splits a budget/bandwidth/compute/resource across competing requests, wants a fair rationing that favors the small, needs to divide something scarce without starving anyone or overspending, or asks "how do I split this fairly?". Pairs with osmosis and fission.
---

# capillary

Water climbs higher in a narrower tube - the thinner the channel, the stronger the pull. Invert that and you get a fair allocation principle: satisfy the small, strong-pull demands completely, then share what's left equally among the larger ones. That is max-min fairness (progressive water-filling): no one is over-filled past what they asked, the supply is never exceeded, and the smallest needs are never starved by a greedy large one.

## The tool (ships with this skill)

`capillary.py` - pure stdlib, deterministic, selftest 6/6:

```
from capillary import allocate
allocate(10, [2, 5, 20])   # -> allocation [2, 4, 4]; used 10; leftover 0; fully_met [0]
python capillary.py --selftest
```

- Meets the smallest demands fully first, splits the remainder equally among the rest (capped at each one's demand); returns the allocation, what was used, leftover, and who was fully met.
- Abundant supply meets everyone and reports leftover; scarce supply splits thin and equal.

## When to use it

Dividing a budget across teams, bandwidth across flows, compute across jobs, a scarce inventory across orders - any time a greedy "first come gets it all" would starve the small requests. Max-min fairness is the standard honest answer. For simply leveling an uneven distribution toward equal (conserving the total), use `osmosis`; for a clean split into two balanced halves, use `fission`. `capillary` is specifically supply-vs-demand with per-party caps.
