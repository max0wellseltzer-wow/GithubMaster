---
name: union-find
description: Maintain groups of arbitrary hashable items with disjoint-set union (path compression + union by size) - union(a, b), find(x), connected(a, b), component sizes, groups() - and cluster a list of "same-as" pairs into transitively merged groups in one call. Use this whenever Max wants to dedup records, merge entities or aliases (tickers, symbols, market names, accounts, duplicate files), group things linked by "a is the same as b" facts, count connected components or islands, ask "are these two in the same group?", or keep clusters up to date as new links arrive without re-running a graph search - and to find the percolation tipping point where scattered pieces suddenly connect as links are added ("at what point does this all link up?", how many links for full connectivity, when a giant cluster forms, how robust connectivity is). Pairs with candidate-then-gate, minhash, keystone-find and changepoint.
---

# union-find

When "a is the same as b" facts arrive one at a time, the groups they imply are connected components, and union-find keeps them current in near-constant time per fact. Every item points toward a representative. Merging links two representatives, smaller tree under larger, and each lookup flattens the path it walked. You never rebuild a graph or rerun a BFS to answer "same group?".

## The tool (ships with this skill)

`union_find.py` - pure stdlib, selftest 7/7:

```
from union_find import UnionFind, cluster
uf = UnionFind(); uf.union("BTC", "XBT"); uf.connected("XBT", "BTC"); uf.size("BTC")
cluster([("a", "b"), ("b", "c"), ("x", "y")], items=["z"])   # [['a','b','c'], ['x','y'], ['z']]
python union_find.py pairs.json                               # JSON [[a, b], ...] -> clusters
python union_find.py --selftest   # 50 random graphs + 2000 connected() queries match BFS exactly
```

- Items are created lazily on first touch. Any hashable works (strings, ints, tuples). Unhashable items raise TypeError, and malformed pairs raise ValueError.
- `union` returns True only when it merged two separate groups. `component_count` and `component_sizes()` are kept current.
- Union by size bounds tree depth by log2(n) even before compression (measured: depth 12 at n=4296).

## Uses and limits

Use it for entity resolution after a matcher proposes pairs, alias tables, duplicate-record cleanup, and percolation-style "is it connected yet?" checks. The main caveat is transitivity: one wrong same-as pair fuses two whole clusters, so gate the pairs first (candidate-then-gate, or minhash for near-duplicate candidates) and check the largest groups. It cannot split a group again; to undo links, rebuild from the corrected pair list. Compared with the percolation view below, which studies WHEN a network becomes connected, union-find is the bookkeeping engine that answers connectivity for your actual links.

## Connectivity tipping point (merged from percolation)

Add links one at a time and connectivity does not grow smoothly: many small islands, then near a critical density a giant component snaps into being. `percolate` adds edges in order (union-find inside) and reports when that happens.

```
from percolation import percolate
r = percolate(n_nodes, edges_in_order)      # edges are pairs of node ids 0..n-1
# r = {connected, connected_at_step, components, largest_component, largest_trajectory}
python percolation.py --selftest   # 6/6
```
`connected_at_step` is when the graph first becomes fully connected (`None` if never); `largest_trajectory` is the biggest component after each edge - the jump marks the transition. Feed edges randomly for the classic threshold, or by weight/priority to model a build-out. It finds WHEN connectivity appears; `keystone-find` finds which node it then hangs on; `changepoint` is the general tipping-point detector for a numeric series.
