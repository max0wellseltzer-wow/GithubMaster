---
name: convex-hull
description: Compute the minimal convex boundary that wraps a set of 2-D points - the outer envelope and the extreme points that define it - and test whether a point is inside. Use this whenever Max wants the outline/boundary/envelope of a point set, the extreme or corner points, a 2-D feasible region or frontier, outlier bounds, or asks "what's the outer shape of these points / is this point inside?". Pairs with gravity-cluster and caustics.
---

# convex-hull

Snap a rubber band around a handful of pins and it settles on the outermost ones, ignoring the rest - that's the convex hull, the smallest convex shape containing every point. The hull is defined entirely by its EXTREME points; everything interior is irrelevant to the outline. It answers "what's the outer envelope of this set, which points define it, and is a given point inside or outside?".

## The tool (ships with this skill)

`convex_hull.py` - pure stdlib (Andrew's monotone chain), deterministic, selftest 6/6:

```
from convex_hull import hull, point_in_hull
hull(points)                 # CCW list of the extreme points (interior & collinear dropped)
point_in_hull(pt, hull_pts)  # True if inside or on the boundary
python convex_hull.py --selftest
```

## Uses

The boundary of a 2-D point cloud, the extreme points of a dataset, a 2-D feasible region or trade-off frontier, a containment test, or an outlier envelope (points far outside the hull of the bulk). `convex-hull` gives the exact outer geometry; `gravity-cluster` groups points by attraction and finds loners; `caustics` finds where points concentrate. Note it's 2-D and convex - a non-convex outline (a concave shape, an alpha-shape) needs a different tool.
