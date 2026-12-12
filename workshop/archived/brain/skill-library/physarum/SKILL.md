---
name: physarum
description: Design a network the way the slime mould Physarum does (Tero et al. 2010) - start from a dense candidate graph over positioned nodes, solve Kirchhoff flows between a rotating source and sink, thicken tubes that carry flow and let idle ones wither, prune, and report total length, fault tolerance (share of single-edge cuts that keep it connected) and mean path stretch against the minimum spanning tree and the full graph. Use this whenever Max needs a cheap but robust network or topology (data feeds, servers, routes, links between venues or services), asks for something between a fragile spanning tree and an everything-to-everything mesh, or wants to see the cost vs resilience vs detour trade-off of a layout. Pairs with shortest-path, union-find, matrix-lite, pollinator-routing and capillary.
---

# physarum

Seed: **in-between kingdoms (slime moulds) x cross-pollinate network**. Tero et al. 2010 (*Science* 327, "Rules for biologically inspired adaptive network design") put oat flakes on a map at the positions of the cities around Tokyo. *Physarum polycephalum* grew a tube network that matched the real rail system on cost, transport efficiency and fault tolerance. The rule behind it is local. Flow through a tube thickens it, and a tube that carries nothing withers. In the model, tubes have conductance D, and flux Q_ij = D_ij/L_ij·(p_i - p_j) obeys Kirchhoff's law with one food source and one sink per step. Conductances then adapt by **dD/dt = f(|Q|) - D with f(Q) = Q^μ/(1+Q^μ)**. This is the sigmoidal form; **its exact form and constants are from memory - verify against the Tero 2010 Methods** (and Tero, Kobayashi & Nakagaki 2007, *J. Theor. Biol.* 244). Rotating the source and sink makes tubes that serve many routes survive, so loops that give redundancy are kept.

## The tool (ships with this skill)

`physarum.py` - pure stdlib, uses matrix-lite's `solve` for the pressures, seeded, selftest 7/7 (under 2 s):

```
from physarum import knn_graph, grow, evaluate, mst, compare
edges = knn_graph(nodes, k=4, radius=None)              # dense candidate graph
net = grow(nodes, edges, mu=1.8, I0=2.0, dt=0.1, steps=400, prune=0.05, terminals=None, seed=0)
evaluate(nodes, net["edges"])     # length, connected, fault_tolerance, mean_stretch
compare(nodes, edges)             # physarum vs mst vs full candidate graph
```

- Larger `mu` makes the rule more winner-take-all, giving sparser and cheaper networks. Smaller `mu` keeps more tubes, giving more robust and longer networks. Larger `I0` keeps more tubes alive. Use `terminals` when only some nodes are food sources and the rest are optional junctions.
- Selftest on a jittered ring of 12 points: the network keeps 12 of 24 candidate tubes, with length 6.19 against 18.14 for the full graph and 5.61 for the MST. Its fault tolerance is 1.00 against the MST's 0.00, and its mean stretch is 1.17 against the MST's 1.62 and the full graph's 1.14. A lone tube converges to f(I0) exactly, and a dead-end tube withers.

## Uses and limits

Use it for a first layout of links between feeds, machines or venues where every link costs something and any single link can fail. Compare its three numbers against the MST (cheapest, fragile) and the mesh (robust, expensive) before choosing. Each step is a dense O(n³) solve, so it is fine up to about 40 nodes. It is a heuristic with no optimality guarantee. Results depend on `mu`, `I0`, `prune` and the step count, so sweep them and keep the run whose trade-off you want. Distances are straight-line Euclidean. Pass your own `edges` when the real link costs differ.
