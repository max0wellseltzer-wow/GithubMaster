"""physarum - adaptive network design by the slime-mould flow rule (backs the physarum skill).

Seed: in-between kingdoms (slime moulds) x cross-pollinate network. Tero et al. 2010 (Science 327, "Rules for
biologically inspired adaptive network design") grew Physarum polycephalum over a map of cities around Tokyo
and modelled it: tubes carry flow, flow thickens tubes, unused tubes wither. The resulting networks match the
real rail network on cost, efficiency and fault tolerance.

Model (from memory - verify Tero 2010 Methods / Tero, Kobayashi & Nakagaki 2007 J. Theor. Biol. 244):
    flux on tube ij:   Q_ij = D_ij / L_ij * (p_i - p_j)
    Kirchhoff:         sum_j Q_ij = +I0 at the source, -I0 at the sink, 0 elsewhere  (linear solve for p)
    adaptation:        dD_ij/dt = f(|Q_ij|) - D_ij,   f(Q) = Q^mu / (1 + Q^mu)
Each step a random pair of terminals is source and sink (the rotating food sources). Tubes whose conductance
falls below `prune` are removed at the end. The pressure solve uses the matrix-lite skill.

    from physarum import knn_graph, grow, evaluate, mst
    nodes = [(x, y), ...]; edges = knn_graph(nodes, k=4)
    net = grow(nodes, edges, mu=1.8, steps=400, seed=0)        # -> kept edges + conductances
    evaluate(nodes, net["edges"])                               # length, fault tolerance, mean stretch
    python physarum.py --selftest
"""
from __future__ import annotations

import heapq
import math
import random
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "matrix-lite"))
from matrix_lite import solve  # noqa: E402  (sibling skill)


def _length(nodes, e):
    (x1, y1), (x2, y2) = nodes[e[0]], nodes[e[1]]
    return math.hypot(x1 - x2, y1 - y2)


def knn_graph(nodes, k=4, radius=None):
    """Dense candidate graph: each node joined to its k nearest (and to everything within `radius`)."""
    edges = set()
    for i in range(len(nodes)):
        d = sorted((math.hypot(nodes[i][0] - nodes[j][0], nodes[i][1] - nodes[j][1]), j)
                   for j in range(len(nodes)) if j != i)
        for r, j in d[:k]:
            edges.add((min(i, j), max(i, j)))
        if radius is not None:
            for r, j in d:
                if r <= radius:
                    edges.add((min(i, j), max(i, j)))
    return sorted(edges)


def _validate(nodes, edges):
    if len(nodes) < 3:
        raise ValueError("need at least 3 nodes")
    if len(set(map(tuple, nodes))) != len(nodes):
        raise ValueError("duplicate node positions (zero-length tubes)")
    if any(a == b or not (0 <= a < len(nodes) and 0 <= b < len(nodes)) for a, b in edges):
        raise ValueError("edges must join two different existing nodes")
    if not _connected(len(nodes), edges):
        raise ValueError("candidate graph is not connected")


def _connected(n, edges):
    adj = {i: [] for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    seen, stack = {0}, [0]
    while stack:
        for v in adj[stack.pop()]:
            if v not in seen:
                seen.add(v)
                stack.append(v)
    return len(seen) == n


def _pressures(n, edges, cond, lens, src, snk, I0):
    """Kirchhoff: Laplacian with weights D/L, sink grounded (p = 0), solved for the other nodes."""
    idx = [i for i in range(n) if i != snk]
    pos = {v: k for k, v in enumerate(idx)}
    A = [[0.0] * len(idx) for _ in idx]
    for (a, b), d, L in zip(edges, cond, lens):
        w = max(d, 1e-9) / L
        for u, v in ((a, b), (b, a)):
            if u != snk:
                A[pos[u]][pos[u]] += w
                if v != snk:
                    A[pos[u]][pos[v]] -= w
    rhs = [0.0] * len(idx)
    rhs[pos[src]] = I0
    sol = solve(A, rhs)
    p = [0.0] * n
    for v, k in pos.items():
        p[v] = sol[k]
    return p


def grow(nodes, edges, mu=1.8, I0=2.0, dt=0.1, steps=400, prune=0.05, terminals=None, seed=0) -> dict:
    if mu <= 0 or I0 <= 0 or dt <= 0 or steps < 1 or prune < 0:
        raise ValueError("need mu > 0, I0 > 0, dt > 0, steps >= 1, prune >= 0")
    edges = [tuple(sorted(e)) for e in edges]
    _validate(nodes, edges)
    n = len(nodes)
    terminals = list(range(n)) if terminals is None else list(terminals)
    if len(terminals) < 2:
        raise ValueError("need at least two terminals (food sources)")
    rng = random.Random(f"physarum/{seed}")
    lens = [_length(nodes, e) for e in edges]
    cond = [1.0] * len(edges)
    for _ in range(steps):
        src, snk = rng.sample(terminals, 2)
        p = _pressures(n, edges, cond, lens, src, snk, I0)
        for k, ((a, b), L) in enumerate(zip(edges, lens)):
            q = abs(cond[k] / L * (p[a] - p[b]))
            f = q ** mu / (1.0 + q ** mu)
            cond[k] += dt * (f - cond[k])
    kept = [e for e, d in zip(edges, cond) if d >= prune]
    return {"edges": kept, "conductance": dict(zip(edges, cond)), "candidates": len(edges),
            "params": {"mu": mu, "I0": I0, "dt": dt, "steps": steps, "prune": prune, "seed": seed}}


def mst(nodes, edges):
    """Kruskal minimum spanning tree of the candidate graph."""
    parent = list(range(len(nodes)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    out = []
    for e in sorted(edges, key=lambda e: _length(nodes, e)):
        ra, rb = find(e[0]), find(e[1])
        if ra != rb:
            parent[ra] = rb
            out.append(tuple(sorted(e)))
    return out


def _dijkstra(n, adj, s):
    dist = [math.inf] * n
    dist[s] = 0.0
    h = [(0.0, s)]
    while h:
        d, u = heapq.heappop(h)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            if d + w < dist[v]:
                dist[v] = d + w
                heapq.heappush(h, (dist[v], v))
    return dist


def evaluate(nodes, edges) -> dict:
    """Total length; fault tolerance = share of single-edge removals that keep the graph connected;
    mean stretch = mean over node pairs of (network path length / straight-line distance)."""
    n = len(nodes)
    connected = _connected(n, edges)
    ft = (sum(_connected(n, [e for e in edges if e != x]) for x in edges) / len(edges)) if edges else 0.0
    adj = {i: [] for i in range(n)}
    for a, b in edges:
        w = _length(nodes, (a, b))
        adj[a].append((b, w))
        adj[b].append((a, w))
    stretch, cnt = 0.0, 0
    for i in range(n):
        dist = _dijkstra(n, adj, i)
        for j in range(i + 1, n):
            stretch += dist[j] / math.hypot(nodes[i][0] - nodes[j][0], nodes[i][1] - nodes[j][1])
            cnt += 1
    return {"edges": len(edges), "length": sum(_length(nodes, e) for e in edges), "connected": connected,
            "fault_tolerance": ft, "mean_stretch": stretch / cnt if connected else math.inf}


def compare(nodes, edges, **kw) -> dict:
    net = grow(nodes, edges, **kw)
    return {"physarum": evaluate(nodes, net["edges"]), "mst": evaluate(nodes, mst(nodes, edges)),
            "full": evaluate(nodes, edges), "net": net}


def _selftest() -> bool:
    ok = {}
    rng = random.Random("physarum/selftest")
    n = 12
    ring = [(math.cos(2 * math.pi * i / n) + rng.uniform(-0.05, 0.05),
             math.sin(2 * math.pi * i / n) + rng.uniform(-0.05, 0.05)) for i in range(n)]
    seed = rng.randrange(10**6)
    edges = knn_graph(ring, k=4)
    c = compare(ring, edges, seed=seed)
    for k in ("physarum", "mst", "full"):
        e = c[k]
        print(f"  {k:>8}: {e['edges']:2d} edges, length {e['length']:.2f}, fault tolerance "
              f"{e['fault_tolerance']:.2f}, mean stretch {e['mean_stretch']:.3f}")
    ph, ms, fu = c["physarum"], c["mst"], c["full"]
    ok["physarum network is connected"] = ph["connected"]
    ok["shorter than the full candidate graph"] = ph["length"] < fu["length"]
    ok["more fault tolerant than the MST on a ring of points"] = ph["fault_tolerance"] > ms["fault_tolerance"]
    ok["lower mean path stretch than the MST (the ring is kept closed)"] = ph["mean_stretch"] < ms["mean_stretch"]
    two = grow([(0, 0), (1, 0), (5, 5)], [(0, 1), (1, 2)], mu=1.8, I0=2.0, steps=300, terminals=[0, 1], prune=0.0)
    d01, d12 = two["conductance"][(0, 1)], two["conductance"][(1, 2)]   # all of I0 flows on 0-1; 1-2 is a dead end
    ok["adaptation rule: a lone tube converges to f(I0) = I0^mu/(1+I0^mu), a flowless tube withers"] = (
        abs(d01 - 2.0 ** 1.8 / (1 + 2.0 ** 1.8)) < 1e-3 and d12 < 1e-3)
    ok["deterministic with seed"] = grow(ring, edges, seed=seed, steps=60)["edges"] == \
        grow(ring, edges, seed=seed, steps=60)["edges"]
    try:
        grow(ring + [ring[0]], edges)
        ok["planted bad input (duplicate node position) is rejected"] = False
    except ValueError:
        ok["planted bad input (duplicate node position) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
