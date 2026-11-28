---
name: gravity-cluster
description: Cluster items by mutual attraction (mass times mass over distance squared), binding bodies whose pull exceeds a threshold and surfacing the lone outliers that bind to nothing - a mass/importance-aware clustering that naturally finds the stragglers. Use this whenever Max wants to group points/items and also spot outliers, cluster with weights/importance where heavy items pull harder, find natural systems and the drifters between them, or asks "what groups together, and what's off on its own?". Pairs with crystallize and diffuse-rank.
---

# gravity-cluster

Gravity clumps matter into systems and leaves the too-far, too-light bodies drifting alone - which is a lovely clustering lens because it finds the groups AND the outliers in one pass. Attraction between two items is `mass_a * mass_b / distance^2`: heavy (important) items pull harder and reach further, so clustering respects weight, not just proximity. Bodies bound above a threshold form a cluster; anything that binds to nothing is a lone body worth a second look.

## The tool (ships with this skill)

`gravity_cluster.py` - pure stdlib (union-find), deterministic, selftest 6/6:

```
from gravity_cluster import gravity_cluster
r = gravity_cluster(positions, masses=None, threshold=1.0)
# positions: {name: coord (number or tuple)}; -> {clusters, lone_bodies, n_clusters, strongest_bond}
python gravity_cluster.py --selftest
```

- **threshold** sets how strong a bond must be to bind; `strongest_bond` in the result helps you calibrate it.
- **masses** weight the pull - a heavy body captures more distant ones (importance-aware grouping), and the light drifters fall out as `lone_bodies`.

## Reading it

The `lone_bodies` are often the interesting part - the outliers nothing pulled in. Use it to cluster with importance weighting and get anomaly-spotting for free. `gravity-cluster` partitions the whole set at once and finds loners; `crystallize` instead grows one region from a seed you choose; `diffuse-rank` ranks importance within a graph rather than clustering by distance. Reach for whichever matches whether you have a whole set to partition, a seed to grow from, or a network to rank.
