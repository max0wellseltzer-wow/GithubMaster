"""shortest_path - cheapest route through a weighted graph with Dijkstra, plus the path itself (backs shortest-path).

Dijkstra's algorithm finds the minimum-total-weight path from a source to every reachable node (non-negative
weights). This returns the distance and the actual node-by-node path, reports unreachable targets as None
instead of guessing, and REFUSES negative weights (Dijkstra is wrong with them - use Bellman-Ford, included
here as the reference). Useful for routing, dependency/cost chains, cheapest conversion paths (FX, fees), and
"least-friction" sequences. Pure stdlib (heapq).

    from shortest_path import dijkstra, path_to, bellman_ford
    dist, prev = dijkstra(graph, "A")          # graph = {node: {neighbor: weight}}
    path_to(prev, "A", "D")                    # ["A", ..., "D"] or None
    python shortest_path.py --selftest
"""
from __future__ import annotations

import heapq
import math
import random
import sys


def dijkstra(graph: dict, source):
    for u, nbrs in graph.items():
        for v, w in nbrs.items():
            if w < 0:
                raise ValueError(f"negative weight {u}->{v} ({w}); Dijkstra is invalid - use bellman_ford")
    dist = {source: 0.0}
    prev = {}
    heap = [(0.0, 0, source)]
    tie = 1
    done = set()
    while heap:
        d, _, u = heapq.heappop(heap)
        if u in done:
            continue
        done.add(u)
        for v, w in graph.get(u, {}).items():
            nd = d + w
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(heap, (nd, tie, v))
                tie += 1
    return dist, prev


def path_to(prev: dict, source, target):
    if target != source and target not in prev:
        return None
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    return path[::-1]


def bellman_ford(graph: dict, source) -> dict:
    """Reference shortest distances (handles negative weights; no negative-cycle support needed here)."""
    nodes = set(graph) | {v for n in graph.values() for v in n}
    dist = {n: math.inf for n in nodes}
    dist[source] = 0.0
    for _ in range(len(nodes) - 1):
        for u, nbrs in graph.items():
            for v, w in nbrs.items():
                if dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w
    return dist


def _selftest() -> bool:
    ok = {}
    g = {"A": {"B": 4, "C": 1}, "C": {"B": 2, "D": 7}, "B": {"D": 1}, "D": {}, "Z": {}}
    dist, prev = dijkstra(g, "A")
    ok["shortest distance A->D is 4 (A-C-B-D)"] = (dist["D"] == 4)
    ok["the path is reconstructed (A, C, B, D)"] = (path_to(prev, "A", "D") == ["A", "C", "B", "D"])
    ok["an unreachable node reports None, not a guess"] = (path_to(prev, "A", "Z") is None and "Z" not in dist)
    ok["the path to the source itself is [source]"] = (path_to(prev, "A", "A") == ["A"])
    neg = False
    try:
        dijkstra({"A": {"B": -1}}, "A")
    except ValueError:
        neg = True
    ok["a negative weight is refused"] = neg
    # agreement with Bellman-Ford on random non-negative graphs
    agree = True
    for s in range(20):
        r = random.Random(s)
        gg = {i: {j: r.randint(1, 9) for j in range(8) if j != i and r.random() < 0.3} for i in range(8)}
        dd, _ = dijkstra(gg, 0)
        bf = bellman_ford(gg, 0)
        if any(abs(dd.get(n, math.inf) - bf[n]) > 1e-9 for n in bf):
            agree = False
    ok["matches Bellman-Ford on 20 random graphs"] = agree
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
