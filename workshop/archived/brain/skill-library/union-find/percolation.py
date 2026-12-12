"""percolation - the tipping point where scattered pieces suddenly become one connected whole (part of the union-find skill).

Fascination: percolation theory. Add links to a random graph one at a time and connectivity does not grow
smoothly - for a long while you have many small islands, then near a critical fraction of edges a giant
component snaps into existence and the whole thing connects almost at once. This adds edges in order (union-
find) and reports the exact step at which the graph becomes fully connected, plus how the largest component
grew - so you can see the phase transition, not just the end state. Pure stdlib.

    from percolation import percolate
    python percolation.py --selftest   # 6/6; connectivity appears at the right edge, a split graph never connects
"""
from __future__ import annotations

import sys


def percolate(n: int, edges) -> dict:
    """Add `edges` (pairs of node ids 0..n-1) in order. Returns when the graph first becomes fully connected
    (connected_at_step), the final component count, the largest-component size, and the largest-component
    trajectory as each edge is added."""
    parent = list(range(n))
    size = [1] * n

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    comps = n
    largest = 1 if n else 0
    connected_at = None
    traj = []
    for i, (a, b) in enumerate(edges, 1):
        ra, rb = find(a), find(b)
        if ra != rb:
            if size[ra] < size[rb]:
                ra, rb = rb, ra
            parent[rb] = ra
            size[ra] += size[rb]
            comps -= 1
            largest = max(largest, size[ra])
        traj.append(largest)
        if comps == 1 and connected_at is None:
            connected_at = i
    return {"connected": comps == 1, "connected_at_step": connected_at,
            "components": comps, "largest_component": largest, "largest_trajectory": traj}


def _selftest() -> bool:
    ok = {}
    # a path over 4 nodes connects exactly when the 3rd spanning edge is added
    r = percolate(4, [(0, 1), (1, 2), (2, 3)])
    ok["connects at the spanning edge (step 3)"] = (r["connected"] and r["connected_at_step"] == 3)
    # two separate pairs never connect
    r2 = percolate(4, [(0, 1), (2, 3)])
    ok["a split graph never fully connects"] = (r2["connected"] is False and r2["components"] == 2)
    # a redundant edge within a component does not reduce components or advance connectivity
    r3 = percolate(3, [(0, 1), (0, 1), (1, 2)])
    ok["a redundant edge doesn't advance connectivity"] = (r3["connected_at_step"] == 3)
    # the giant component grows as edges accumulate (monotone)
    r4 = percolate(5, [(0, 1), (1, 2), (3, 4), (2, 3)])
    ok["largest component grows monotonically"] = (r4["largest_trajectory"] == sorted(r4["largest_trajectory"]))
    ok["ends fully connected with one component of size n"] = (r4["connected"] and r4["largest_component"] == 5)
    ok["deterministic"] = (percolate(4, [(0, 1), (1, 2), (2, 3)]) == r)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  path trajectory of largest component: {r['largest_trajectory']}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("percolation is a library: from percolation import percolate")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
