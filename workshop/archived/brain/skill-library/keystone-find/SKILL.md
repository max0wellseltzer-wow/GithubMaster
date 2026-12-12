---
name: keystone-find
description: Find the load-bearing nodes in a graph - the articulation points whose removal fragments the whole into disconnected pieces - so you know which module/service/person/dependency the system cannot survive losing. Use this whenever Max has a dependency graph, network, org chart, or pipeline and wants to find single points of failure, the most critical node, what to shore up first, or asks "what breaks everything if it goes down?". Pairs with chimera and tree-status.
---

# keystone-find

A keystone species is a tiny fraction of an ecosystem's biomass, yet removing it collapses the whole web; one block in Jenga holds the tower. Graphs have the exact analog - articulation points, whose removal splits the graph into disconnected components. Finding them tells you the single points of failure in a dependency network, a service mesh, or an org chart: the nodes worth hardening, documenting, or giving a backup, before they take everything down with them.

## The tool (ships with this skill)

`keystone_find.py` - pure stdlib (DFS lowlink), deterministic, selftest 6/6:

```
from keystone_find import keystones, articulation_points
g = {"a": {"b"}, "b": {"a", "c"}, "c": {"b"}}   # undirected: {node: set(neighbors)}
keystones(g)   # -> {keystones: [...], count, resilient}
python keystone_find.py --selftest
```

- Input is an undirected graph as `{node: set(neighbors)}`; make it symmetric (both directions present).
- `resilient=True` means no single node disconnects the graph - a healthy sign for a critical network.

## Reading the result

A node in `keystones` is one whose loss partitions the system - the dependency every path runs through, the one integration two clusters share. Harden those first. An empty keystone set is good news: the structure degrades gracefully rather than shattering. Build the graph from whatever "depends on / connects to" relation matters (imports, calls, service edges, handoffs). To then stress-test whether a proposed set of components can even coexist, use `chimera`; to see the live state of a repo's submodule graph, `tree-status`.
