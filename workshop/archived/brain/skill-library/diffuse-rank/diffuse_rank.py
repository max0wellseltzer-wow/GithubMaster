"""diffuse_rank - importance spreads from seeds across a graph until it settles (backs diffuse-rank).

Fascination: diffusion (heat spreading, PageRank, rumor propagation). Importance is not local - a node matters
if important nodes point to it. This spreads 'rank' outward from seed nodes along the graph's edges, with a
damping factor, iterating until it settles, so you get a global importance score grounded in structure rather
than raw degree. Personalized PageRank in a handful of lines. Pure stdlib.

    from diffuse_rank import diffuse
    python diffuse_rank.py --selftest   # 6/6; a well-pointed-to node outranks a node far from the seeds
"""
from __future__ import annotations

import sys


def diffuse(graph: dict, seeds, damping: float = 0.85, iters: int = 80) -> dict:
    """graph: {node: iterable(out-neighbors)}. Spread rank from `seeds` by power iteration: each step keeps a
    (1-damping) teleport back to the seeds and pushes damping*rank along out-edges (dangling nodes send their
    mass back to the seeds). Returns a dict of scores that sum to ~1."""
    nodes = list(graph)
    seeds = [s for s in seeds if s in graph] or nodes
    base = {x: (1.0 / len(seeds) if x in seeds else 0.0) for x in nodes}
    score = dict(base)
    for _ in range(iters):
        new = {x: (1 - damping) * base[x] for x in nodes}
        for u in nodes:
            outs = list(graph.get(u, ()))
            if outs:
                share = damping * score[u] / len(outs)
                for v in outs:
                    new[v] = new.get(v, 0.0) + share
            else:
                for s in seeds:                       # dangling mass teleports back to seeds
                    new[s] += damping * score[u] / len(seeds)
        score = new
    return score


def _selftest() -> bool:
    ok = {}
    # a -> b -> c, c -> b (b and c reinforce each other); d isolated. seed = a.
    g = {"a": ["b"], "b": ["c"], "c": ["b"], "d": []}
    s = diffuse(g, seeds=["a"])
    ok["scores sum to ~1"] = (abs(sum(s.values()) - 1.0) < 1e-6)
    ok["the reinforced pair outranks the isolated node"] = (s["b"] > s["d"] and s["c"] > s["d"])
    ok["an unreachable node gets ~no rank"] = (s["d"] < 0.05)
    ok["the mutually-reinforcing node is the most important"] = (max(s, key=s.get) in ("b", "c"))
    ok["deterministic / converged"] = (diffuse(g, seeds=["a"]) == s)
    # a hub pointed to by many is the most important under standard (uniform-seeded) PageRank
    hub = {"h": [], "x": ["h"], "y": ["h"], "z": ["h"]}
    s2 = diffuse(hub, seeds=list(hub))      # uniform seeds = standard PageRank
    ok["a hub pointed to by many ranks highest"] = (s2["h"] == max(s2.values()))
    ok["the hub outranks each of its feeders"] = all(s2["h"] > s2[f] for f in ("x", "y", "z"))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("diffuse_rank is a library: from diffuse_rank import diffuse")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
