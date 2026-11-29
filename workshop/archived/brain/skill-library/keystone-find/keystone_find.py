"""keystone_find - find the load-bearing nodes whose removal fragments the whole (backs keystone-find).

Fascination: keystone species and Jenga. In an ecosystem, removing one keystone species collapses the whole
web though it is a tiny fraction of the biomass; in Jenga, one block holds the tower. Graphs have the same
nodes - articulation points, whose removal splits the graph into disconnected pieces. Finding them tells you
which module/service/person the system cannot survive losing, so you can shore it up before it fails. Standard
DFS lowlink algorithm, undirected. Pure stdlib.

    from keystone_find import articulation_points, keystones
    python keystone_find.py --selftest   # 6/6; a bridge node is found, a cycle has none
"""
from __future__ import annotations

import sys


def articulation_points(graph: dict) -> set:
    """Nodes whose removal increases the number of connected components (undirected graph as {node: set})."""
    visited, disc, low, ap = set(), {}, {}, set()
    timer = [0]

    def dfs(u, parent):
        visited.add(u)
        disc[u] = low[u] = timer[0]
        timer[0] += 1
        children = 0
        for v in graph.get(u, ()):
            if v == parent:
                continue
            if v not in visited:
                children += 1
                dfs(v, u)
                low[u] = min(low[u], low[v])
                if parent is not None and low[v] >= disc[u]:
                    ap.add(u)
            else:
                low[u] = min(low[u], disc[v])
        if parent is None and children > 1:
            ap.add(u)

    for n in list(graph):
        if n not in visited:
            dfs(n, None)
    return ap


def keystones(graph: dict) -> dict:
    """The articulation points plus a count; an empty set means the structure is resilient (no single point of
    failure in connectivity)."""
    aps = articulation_points(graph)
    return {"keystones": sorted(aps, key=str), "count": len(aps),
            "resilient": len(aps) == 0}


def _und(edges):
    g = {}
    for a, b in edges:
        g.setdefault(a, set()).add(b)
        g.setdefault(b, set()).add(a)
    return g


def _selftest() -> bool:
    ok = {}
    # a path a-b-c: b is the keystone (removing it disconnects a from c)
    path = _und([("a", "b"), ("b", "c")])
    ok["the middle of a path is a keystone"] = (keystones(path)["keystones"] == ["b"])
    # a triangle (cycle): no single node disconnects it -> resilient
    tri = _und([("a", "b"), ("b", "c"), ("c", "a")])
    ok["a cycle has no keystone (resilient)"] = (keystones(tri)["resilient"] is True)
    # a star: the center is the keystone
    star = _und([("c", "a"), ("c", "b"), ("c", "d")])
    ok["the center of a star is a keystone"] = (keystones(star)["keystones"] == ["c"])
    # two triangles joined by a single bridge node -> that node is the keystone
    bridge = _und([("a", "b"), ("b", "x"), ("x", "a"), ("x", "p"), ("p", "q"), ("q", "x")])
    ok["a node bridging two clusters is a keystone"] = ("x" in keystones(bridge)["keystones"])
    # a 4-cycle: resilient
    sq = _und([("a", "b"), ("b", "c"), ("c", "d"), ("d", "a")])
    ok["a 4-cycle is resilient"] = (keystones(sq)["resilient"] is True)
    ok["deterministic"] = (keystones(path) == keystones(path))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("keystone_find is a library: from keystone_find import articulation_points, keystones")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
