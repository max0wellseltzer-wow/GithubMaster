---
name: diffuse-rank
description: Rank nodes in a graph by importance that spreads from seeds along the edges (personalized PageRank / diffusion), so a node matters when important nodes point to it - not just by raw degree. Use this whenever Max has a graph/network/dependency structure and wants to find the most important or most central nodes, rank by influence or reachability from some seeds, surface what a set of starting points most connects to, or asks "what matters most in this network?". Pairs with keystone-find and stigmergy.
---

# diffuse-rank

Importance is not local. A page, a module, or a person matters when *important* things point to it - a recursive definition that diffusion resolves: pour rank into some seed nodes and let it flow along the edges, round after round, until it settles. The result is a global importance score grounded in structure. Seed it at specific nodes for personalized importance ("what's central relative to THESE"), or seed every node uniformly for plain PageRank.

## The tool (ships with this skill)

`diffuse_rank.py` - pure stdlib (power iteration), deterministic, selftest 7/7:

```
from diffuse_rank import diffuse
scores = diffuse(graph, seeds=["start"], damping=0.85, iters=80)   # {node: score}, sums to ~1
scores = diffuse(graph, seeds=list(graph))                         # uniform seeds = standard PageRank
python diffuse_rank.py --selftest
```

- `graph` is `{node: iterable(out-neighbors)}` (directed); `seeds` concentrates the teleport mass (personalization). Dangling nodes return their mass to the seeds.

## Reading it, and its sibling

The highest-scoring nodes are the ones the graph's structure (not raw link count) makes important relative to the seeds. Use it to rank dependencies by how central they are, find what a few entry points most rely on, or prioritize by influence. `diffuse-rank` finds what's IMPORTANT; `keystone-find` finds what's LOAD-BEARING (whose removal fragments the graph) - a central node and a single-point-of-failure are related but not the same, so consult both when hardening a system.
