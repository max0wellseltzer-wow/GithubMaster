"""kmeans - partition points into k clusters around centroids (k-means++ seeding, Lloyd iterations) (backs k-means).

The workhorse clustering: choose k starting centroids spread apart (k-means++), assign each point to its nearest
centroid, move each centroid to the mean of its points, repeat until nothing moves. Works on n-dimensional
points. Reports inertia (total squared distance to centroids) so you can compare k values with an elbow scan.
Seeded, so a run is reproducible. Pure stdlib.

    from kmeans import kmeans, elbow
    r = kmeans(points, k=3, seed=0)     # -> {centroids, labels, inertia, iterations}
    elbow(points, ks=range(1, 7))        # inertia per k
    python kmeans.py --selftest
"""
from __future__ import annotations

import random
import sys


def _d2(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b))


def _seed_pp(points, k, rng):
    cents = [list(rng.choice(points))]
    while len(cents) < k:
        d = [min(_d2(p, c) for c in cents) for p in points]
        total = sum(d)
        if total == 0:
            cents.append(list(rng.choice(points)))
            continue
        r = rng.random() * total
        acc = 0.0
        for p, w in zip(points, d):
            acc += w
            if acc >= r:
                cents.append(list(p))
                break
    return cents


def kmeans(points, k: int, seed: int = 0, max_iter: int = 300) -> dict:
    pts = [list(map(float, p)) for p in points]
    if k < 1 or k > len(pts):
        raise ValueError(f"k must be between 1 and the number of points ({len(pts)})")
    rng = random.Random(seed)
    cents = _seed_pp(pts, k, rng)
    labels = [0] * len(pts)
    it = 0
    for it in range(1, max_iter + 1):
        new = [min(range(k), key=lambda j: _d2(p, cents[j])) for p in pts]
        moved = new != labels
        labels = new
        for j in range(k):
            members = [p for p, l in zip(pts, labels) if l == j]
            if members:
                cents[j] = [sum(c) / len(members) for c in zip(*members)]
        if not moved and it > 1:
            break
    inertia = sum(_d2(p, cents[l]) for p, l in zip(pts, labels))
    return {"centroids": cents, "labels": labels, "inertia": inertia, "iterations": it}


def elbow(points, ks, seed: int = 0) -> list:
    return [(k, round(kmeans(points, k, seed)["inertia"], 4)) for k in ks]


def _selftest() -> bool:
    ok = {}
    rng = random.Random(3)
    centers = [(0, 0), (10, 10), (0, 10)]
    pts = [(cx + rng.gauss(0, 0.5), cy + rng.gauss(0, 0.5)) for cx, cy in centers for _ in range(40)]
    r = kmeans(pts, 3, seed=1)
    found = sorted((round(c[0]), round(c[1])) for c in r["centroids"])
    ok["recovers the three true centers"] = (found == sorted(centers))
    ok["each true cluster maps to a single label"] = all(len(set(r["labels"][i * 40:(i + 1) * 40])) == 1 for i in range(3))
    ok["deterministic for a given seed"] = (kmeans(pts, 3, seed=1)["labels"] == r["labels"])
    curve = elbow(pts, range(1, 5))
    ok["inertia falls as k grows (elbow scan)"] = all(curve[i][1] >= curve[i + 1][1] for i in range(len(curve) - 1))
    ok["the elbow is at k=3 (big drop to 3, small after)"] = ((curve[1][1] - curve[2][1]) > 5 * (curve[2][1] - curve[3][1]))
    bad = False
    try:
        kmeans(pts[:2], 3)
    except ValueError:
        bad = True
    ok["k larger than the number of points is rejected"] = bad
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
