"""gravity_cluster - group items by mutual attraction; find the clusters and the lone bodies (backs gravity-cluster).

Fascination: gravity. Massive bodies pull on each other with a force that grows with mass and falls with
distance squared; matter clumps into systems, and a body too far and too light to be captured drifts alone.
As a clustering lens: attraction between two items = (mass_a * mass_b) / distance^2; items whose attraction
exceeds a threshold are bound together, connected groups are clusters, and anything that binds to nothing is a
lone body. A mass/importance-aware clustering that naturally surfaces outliers. Pure stdlib.

    from gravity_cluster import gravity_cluster
    python gravity_cluster.py --selftest   # 6/6; two tight groups cluster, a distant light body is lone
"""
from __future__ import annotations

import sys


def _dist(a, b):
    if isinstance(a, (int, float)):
        return abs(a - b)
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def gravity_cluster(positions: dict, masses: dict | None = None, threshold: float = 1.0, eps: float = 1e-9) -> dict:
    """positions: {name: coord} (a number or an (x, y, ...) tuple). Bind two bodies when their attraction
    mass_a*mass_b/dist^2 exceeds `threshold`; connected bodies form a cluster. Returns the multi-body clusters,
    the lone bodies, and the attraction of the strongest single bond (for calibrating the threshold)."""
    names = list(positions)
    masses = masses or {n: 1.0 for n in names}
    parent = {n: n for n in names}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    strongest = 0.0
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            d = _dist(positions[a], positions[b])
            attr = masses[a] * masses[b] / (d * d + eps)
            strongest = max(strongest, attr)
            if attr > threshold:
                parent[find(a)] = find(b)
    groups = {}
    for n in names:
        groups.setdefault(find(n), []).append(n)
    all_groups = [sorted(g, key=str) for g in groups.values()]
    return {"clusters": [g for g in all_groups if len(g) > 1],
            "lone_bodies": sorted([g[0] for g in all_groups if len(g) == 1], key=str),
            "n_clusters": sum(1 for g in all_groups if len(g) > 1),
            "strongest_bond": round(strongest, 4)}


def _selftest() -> bool:
    ok = {}
    pos = {"a": 0.0, "b": 0.1, "c": 0.2, "d": 10.0, "e": 10.1, "f": 50.0}
    r = gravity_cluster(pos, threshold=1.0)
    ok["two tight groups form two clusters"] = (r["n_clusters"] == 2)
    ok["the near trio clusters together"] = (["a", "b", "c"] in r["clusters"])
    ok["the far pair clusters together"] = (["d", "e"] in r["clusters"])
    ok["a distant light body is left lone"] = (r["lone_bodies"] == ["f"])
    # mass matters: a heavy body reaches further and can capture a distant one
    heavy = gravity_cluster({"sun": 0.0, "planet": 3.0}, masses={"sun": 100.0, "planet": 1.0}, threshold=1.0)
    ok["a heavy body captures a more distant one"] = (heavy["n_clusters"] == 1)
    ok["deterministic"] = (gravity_cluster(pos, threshold=1.0) == r)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("gravity_cluster is a library: from gravity_cluster import gravity_cluster")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
