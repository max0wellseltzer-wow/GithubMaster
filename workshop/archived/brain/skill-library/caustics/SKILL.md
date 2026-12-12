---
name: caustics
description: Find the concentration points where many paths or arrivals pile up - the hotspot a set of endpoints focuses into - versus a diffuse spread with no focus. Use this whenever Max wants to find where requests/errors/trajectories/values concentrate, locate a hotspot or mode, see whether arrivals cluster or spread evenly, or asks "where does everything end up / pile up?". Pairs with gravity-cluster and entropy-meter.
---

# caustics

Caustics are the bright shimmering curves on the floor of a pool - where sunlight, refracted by the wavy surface, FOCUSES, and countless rays pile up. Many systems have them: where do requests land, where do trajectories end, where do errors cluster? This bins endpoints and finds the focus - the location holding an outsized share - and distinguishes a genuine hotspot from a diffuse spread where energy is spread thin and no point dominates.

## The tool (ships with this skill)

`caustics.py` - pure stdlib, deterministic, selftest 6/6:

```
from caustics import focal_points
focal_points(points, bins=10, lo=None, hi=None, min_fraction=0.3)
# -> {counts, peak_bin, peak_range, foci, concentration}
python caustics.py --selftest
```

- **concentration** is the peak bin's share of all points (near 1 = sharp focus, near 1/bins = diffuse); **foci** lists every bin holding at least `min_fraction` of the points.

## Uses and a caveat

Finding load hotspots (where requests concentrate), the mode of a distribution, where many simulated trajectories converge, which key-range gets hammered. One honest caveat the selftest itself surfaced: a tight cluster sitting ON a bin boundary gets split across two bins and looks half as concentrated - choose `bins`/`lo`/`hi` so a real focus falls inside a bin, or read adjacent `foci` together. `caustics` finds density peaks (where things pile up); `gravity-cluster` groups by mutual attraction; `entropy-meter` measures how evenly spread the whole distribution is.
