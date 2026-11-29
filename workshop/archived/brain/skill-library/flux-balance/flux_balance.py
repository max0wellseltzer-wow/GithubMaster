"""flux_balance - check that flow is conserved through a network; find the leaks (backs the flux-balance skill).

Fascination: metabolic flux balance (and Kirchhoff's current law). In a steady-state network - a metabolism, a
pipeline, a power grid, a budget, a data flow - whatever enters an internal node must leave it; nothing
accumulates or vanishes except at designated sources and sinks. A node where inflow != outflow is a leak or a
phantom source: a bug. This sums the flow at every node and flags the internal ones that don't balance. Pure
stdlib.

    from flux_balance import check
    python flux_balance.py --selftest   # 6/6; a conserving network balances; a leak is caught and localized
"""
from __future__ import annotations

import sys


def check(edges, sources=(), sinks=()) -> dict:
    """edges: list of (u, v, flow) directed arcs. Internal nodes (not a source/sink) must have inflow ==
    outflow. Returns whether the network balances and the per-node imbalance (inflow - outflow) for any that
    don't."""
    inflow, outflow, nodes = {}, {}, set()
    for u, v, f in edges:
        outflow[u] = outflow.get(u, 0) + f
        inflow[v] = inflow.get(v, 0) + f
        nodes.add(u)
        nodes.add(v)
    sources, sinks = set(sources), set(sinks)
    imbalances = {}
    for n in nodes:
        if n in sources or n in sinks:
            continue
        bal = inflow.get(n, 0) - outflow.get(n, 0)
        if abs(bal) > 1e-9:
            imbalances[n] = round(bal, 6)
    return {"balanced": not imbalances, "imbalances": imbalances}


def _selftest() -> bool:
    ok = {}
    good = [("s", "a", 10), ("a", "b", 4), ("a", "c", 6), ("b", "t", 4), ("c", "t", 6)]
    r = check(good, sources=["s"], sinks=["t"])
    ok["a conserving network balances"] = (r["balanced"] is True)
    # a leak: a sends only 5 to c (not 6) -> a has surplus inflow, c is starved
    leak = [("s", "a", 10), ("a", "b", 4), ("a", "c", 5), ("b", "t", 4), ("c", "t", 6)]
    rl = check(leak, sources=["s"], sinks=["t"])
    ok["a leak breaks the balance"] = (rl["balanced"] is False)
    ok["the surplus node is localized (a: +1)"] = (rl["imbalances"].get("a") == 1)
    ok["the starved node is localized (c: -1)"] = (rl["imbalances"].get("c") == -1)
    # sources and sinks are exempt from the conservation requirement
    ok["sources/sinks are not flagged"] = ("s" not in rl["imbalances"] and "t" not in rl["imbalances"])
    # if the source is NOT declared, it shows as an imbalance (a phantom producer)
    ru = check(good, sources=[], sinks=["t"])
    ok["an undeclared source shows as an imbalance"] = ("s" in ru["imbalances"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("flux_balance is a library: from flux_balance import check")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
