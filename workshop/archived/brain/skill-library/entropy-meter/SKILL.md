---
name: entropy-meter
description: Measure the disorder/diversity of a distribution with Shannon entropy and flag the extremes - concentration (one bucket swallowing the rest) or heat-death (so uniform the grouping carries no information). Use this whenever Max wants to check balance/diversity/concentration of a distribution, detect config or category sprawl, measure how skewed or how evenly spread something is, compare the information content of two groupings, or asks "how concentrated / how spread out is this?". Pairs with data-hygiene.
---

# entropy-meter

Shannon entropy measures how much structure a distribution carries. Zero entropy means everything sits in one bucket (total order - the grouping is trivial); maximum entropy means perfectly uniform (total disorder, "heat-death" - knowing the bucket tells you nothing). Real, informative distributions live in between, and drift toward either extreme is a signal worth catching: toward concentration (a monopoly bucket) or toward uniformity (categories so even they've stopped meaning anything).

## The tool (ships with this skill)

`entropy_meter.py` - pure stdlib, deterministic, selftest 6/6:

```
from entropy_meter import entropy, normalized_entropy, diagnose
entropy([50, 30, 20])            # Shannon bits
normalized_entropy([50, 30, 20]) # 0..1 (1 = perfectly uniform)
diagnose(counts)                 # -> {entropy_bits, normalized, buckets, state}
python entropy_meter.py --selftest
```

- **entropy** is in bits; **normalized_entropy** scales to 0..1 by the max for that many buckets, so you can compare distributions with different bucket counts.
- **diagnose** labels the distribution `concentrated`, `structured`, or `heat-death` by thresholds you can tune.

## Where it's useful

Checking that a category/label distribution isn't dominated by one value or spread meaninglessly thin; measuring how balanced a partition is; comparing which of two groupings is more informative; watching a metric's distribution flatten (losing structure) or spike (concentrating) over versions. It's a diversity lens - for validating that a new DATA source's distributions look sane before you trust it, pair with `data-hygiene`.
