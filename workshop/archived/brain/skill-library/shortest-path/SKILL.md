---
name: shortest-path
description: Find the cheapest route through a weighted graph with Dijkstra - the minimum total cost and the actual node-by-node path - refusing negative weights (with Bellman-Ford included as the reference) and reporting unreachable targets as None. Use this whenever Max needs the cheapest/fastest/least-friction path through a network, the cheapest conversion chain (FX, fees, hops), routing, or a minimum-cost sequence of steps. Pairs with keystone-find and diffuse-rank.
---

# shortest-path

Dijkstra's algorithm finds the minimum-total-weight path from a start node to every node it can reach, as long as no edge weight is negative. This returns both the cost and the path itself. If a target can't be reached, it returns None rather than a made-up route. It refuses negative weights outright, because Dijkstra quietly gives wrong answers with them. A Bellman-Ford reference is included for that case.

## The tool (ships with this skill)

`shortest_path.py` - pure stdlib (heapq), selftest 6/6:

```
from shortest_path import dijkstra, path_to, bellman_ford
dist, prev = dijkstra(graph, "A")   # graph = {node: {neighbor: weight}}
path_to(prev, "A", "D")             # ["A", "C", "B", "D"] or None if unreachable
python shortest_path.py --selftest  # matches Bellman-Ford on 20 random graphs
```

## Uses

Use it for the cheapest conversion route through exchange or fee hops (weights = costs), routing, the shortest dependency chain, or the lowest-friction sequence of steps. If your costs multiply (rates), take the logs so they add. Use `keystone-find` to see which node every path depends on, and `diffuse-rank` for overall importance rather than a single best route.
