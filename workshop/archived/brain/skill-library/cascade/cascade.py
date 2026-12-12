"""cascade - a threshold chain reaction through a network: a node flips once enough neighbors have (backs cascade).

Fascination: cascades. A rumor, a blackout, a bank run, a viral adoption - each spreads not by mere contact but
by a THRESHOLD: you flip once a large enough fraction of your neighbors already have. That threshold is why some
seeds fizzle and others sweep the whole network, and why a network can look stable until one more failure tips a
hub past its limit. This propagates activation from seeds under per-node thresholds to a fixpoint and reports
how far the cascade spread. Pure stdlib. (Distinct from union-find's percolate, which is pure connectivity with no
threshold.)

    from cascade import propagate
    python cascade.py --selftest   # 6/6; a low threshold sweeps the network; a high one stops the cascade
"""
from __future__ import annotations

import sys


def propagate(graph: dict, seeds, threshold: float = 0.5) -> dict:
    """graph: {node: set(neighbors)} (undirected). A node activates when the FRACTION of its neighbors that are
    active reaches `threshold`. Iterates to a fixpoint. Returns the activated set and the cascade size."""
    active = set(seeds)
    changed = True
    while changed:
        changed = False
        for node in graph:
            if node in active:
                continue
            nb = graph.get(node, set())
            if nb and sum(1 for x in nb if x in active) / len(nb) >= threshold:
                active.add(node)
                changed = True
    total = len(graph)
    return {"activated": sorted(active, key=str), "size": len(active),
            "fraction": round(len(active) / total, 4) if total else 0.0,
            "swept": len(active) == total}


def _und(edges):
    g = {}
    for a, b in edges:
        g.setdefault(a, set()).add(b)
        g.setdefault(b, set()).add(a)
    return g


def _selftest() -> bool:
    ok = {}
    path = _und([("a", "b"), ("b", "c"), ("c", "d"), ("d", "e")])
    # low threshold (half a neighbor): one active neighbor is enough -> sweeps from the seed
    low = propagate(path, ["a"], threshold=0.5)
    ok["a low threshold sweeps the whole chain"] = (low["swept"] is True)
    # high threshold: an interior node needs BOTH neighbors; only one is ever active first -> stalls
    high = propagate(path, ["a"], threshold=1.0)
    ok["a high threshold stops the cascade at the seed"] = (high["size"] == 1)
    # a hub with many neighbors resists a single seed at a moderate threshold
    star = _und([("c", "a"), ("c", "b"), ("c", "d"), ("c", "e")])
    ok["a hub resists one seed at threshold 0.5"] = (propagate(star, ["a"], 0.5)["size"] == 1)  # c needs 2 of 4
    # enough seeds tip the hub
    ok["enough seeds tip the hub over"] = (propagate(star, ["a", "b"], 0.5)["size"] == 5)        # c sees 2/4 -> flips, then d,e
    # a disconnected node never activates
    g2 = _und([("a", "b")])
    g2["lonely"] = set()
    ok["a disconnected node never activates"] = ("lonely" not in propagate(g2, ["a"], 0.5)["activated"])
    ok["the seed itself is always active"] = ("a" in low["activated"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("cascade is a library: from cascade import propagate")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
