---
name: k-means
description: Partition points into k clusters around centroids with k-means (k-means++ seeding, Lloyd iterations), on any number of dimensions, with an elbow scan to choose k. Use this whenever Max wants to group items/points/feature vectors into a fixed number of clusters, segment stocks or regimes by features, find natural groupings and their centers, or asks "split these into k groups". Pairs with gravity-cluster (attraction, finds loners) and caustics (density peaks).
---

# k-means

This is the standard clustering method. It places k centroids spread apart (k-means++), assigns every point to its nearest centroid, moves each centroid to the mean of its points, and repeats until nothing moves. It's fast and simple, it works in any number of dimensions, and it's seeded, so a run is reproducible.

## The tool (ships with this skill)

`kmeans.py` - pure stdlib, selftest 6/6:

```
from kmeans import kmeans, elbow
r = kmeans(points, k=3, seed=0)    # -> {centroids, labels, inertia, iterations}
elbow(points, ks=range(1, 8))       # inertia per k - look for the bend
python kmeans.py --selftest         # recovers 3 planted centers; elbow at k=3
```

## Choosing k and the caveats

Run `elbow` and pick the k where inertia stops dropping sharply. Scale the features first: k-means uses plain distance, so a feature measured in thousands drowns one measured in fractions. It assumes roughly round clusters of similar size. For irregular shapes, outliers, or when you don't know k, `gravity-cluster` (which finds loners) or `caustics` (density peaks) may fit better.
