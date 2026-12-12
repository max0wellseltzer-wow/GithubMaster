---
name: crystallize
description: Grow a connected region outward from a seed, absorbing compatible neighbors until it hits an incompatible boundary - flood-fill / region-growing / "find everything reachably similar to this seed". Use this whenever Max wants to grow a selection from a starting point, extract a connected region, flood-fill an area, find the contiguous block similar to a seed, or expand a cluster from a center until it naturally stops. Pairs with gravity-cluster and keystone-find.
---

# crystallize

In a saturated solution, order doesn't appear everywhere at once - it nucleates at a seed and grows outward, each unit joining only if it fits the lattice, until it reaches a boundary where nothing more fits. That is region-growing, and it's the right tool when the thing you want is "everything connected-and-similar to this starting point": a contiguous block, a flood-filled area, a cluster grown from a chosen center that stops itself at the edge of compatibility.

## The tool (ships with this skill)

`crystallize.py` - pure stdlib, deterministic, selftest 6/6:

```
from crystallize import crystallize
region = crystallize(seeds, neighbors_of, compatible)
# neighbors_of(item) -> candidate neighbors; compatible(a, b) -> bool (does b join next to a?)
python crystallize.py --selftest
```

- Growth is transitive through compatible neighbors and stops cleanly at the first incompatible boundary - it will not leak across a jump.

## crystallize vs gravity-cluster

Both group things, differently. `crystallize` grows ONE region from a seed you choose, following a neighbor relation and a local compatibility test (great for spatial/graph flood-fill and "expand from here"). `gravity-cluster` partitions a WHOLE set at once by mutual attraction and surfaces lone outliers. Use `crystallize` when you have a starting point and a notion of adjacency; use `gravity-cluster` when you want every cluster and the loners found together.
