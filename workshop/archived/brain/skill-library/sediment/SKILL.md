---
name: sediment
description: Keep an append-only layered record where depth encodes age (oldest at the bottom), read any layer by depth, and detect unconformities - time gaps between layers where history is missing. Use this whenever Max wants a time-ordered append-only log with age/depth semantics, to read what state was at a given layer, or to find gaps where no records were deposited (a hiatus, a missing period). Pairs with ratchet and dendro.
---

# sediment

Sediment lays down in layers, oldest at the bottom, youngest on top - read the column and you read history in order. A gap in the record (an unconformity) marks a span of time where nothing was deposited or it eroded away, and geologists spot it from the jump in age between adjacent layers. That is a useful shape for an append-only log: layers go on in time order, depth maps to age, and a large time gap between consecutive layers flags a period of missing history.

## The tool (ships with this skill)

`sediment.py` - pure stdlib, deterministic, selftest 6/6:

```
from sediment import deposit, read_at_depth, unconformities, layer_ages
deposit(strata, item, t)          # lay a layer on top (time must not go backward)
read_at_depth(strata, 0)          # depth 0 = oldest/bottom
unconformities(strata, gap=5)     # time gaps > 5 between consecutive layers
python sediment.py --selftest
```

- Deposits must advance in time (you cannot deposit beneath an existing layer) - that monotonicity is what makes depth encode age, and it's enforced.

## Uses

An append-only event/state log with age-by-depth reading; finding periods where no records landed (a logging gap, a missing data window, a deployment hiatus); reconstructing what state was at an earlier layer. `sediment` is a layered RECORD with gap detection; `ratchet` enforces that a single VALUE only moves forward; `dendro` reads the fat/lean texture of a per-period magnitude series rather than stacking discrete layers.
