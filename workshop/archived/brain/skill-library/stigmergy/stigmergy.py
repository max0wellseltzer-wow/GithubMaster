"""stigmergy - usage leaves a trail that strengthens with use and evaporates without it (backs stigmergy).

Fascination: ant colonies. No ant plans the route; each deposits pheromone on the path it takes and the
pheromone evaporates over time, so heavily-used paths strengthen and abandoned ones fade - coordination with
no central planner, and automatic forgetting. As a tool: a usage-weighted ranking where `deposit` reinforces
an item on each use and `evaporate` decays everything, so hot items rise and stale ones disappear on their
own. Pure stdlib.

    from stigmergy import deposit, evaporate, rank
    python stigmergy.py --selftest   # 6/6; an unused trail evaporates away; a used one persists and ranks
"""
from __future__ import annotations

import sys


def deposit(trail: dict, item, amount: float = 1.0) -> dict:
    """Lay pheromone on `item` (reinforce it). Mutates and returns the trail."""
    trail[item] = trail.get(item, 0.0) + amount
    return trail


def evaporate(trail: dict, rate: float = 0.5, floor: float = 1e-9) -> dict:
    """Decay every trail by `rate` (0..1). Items that fall below `floor` are forgotten (pruned). Returns a
    NEW trail so the decay step is explicit."""
    out = {}
    for k, v in trail.items():
        nv = v * (1 - rate)
        if nv > floor:
            out[k] = nv
    return out


def rank(trail: dict):
    """Items by pheromone strength, strongest first."""
    return sorted(trail.items(), key=lambda kv: (-kv[1], str(kv[0])))


def _selftest() -> bool:
    ok = {}
    t = {}
    for _ in range(3):
        deposit(t, "A")
    deposit(t, "B")
    ok["more-used item ranks higher"] = (rank(t)[0][0] == "A")
    ok["pheromone accumulates with use"] = (t["A"] == 3.0 and t["B"] == 1.0)
    # evaporate repeatedly without redepositing B -> B fades out, A persists (and is kept warm)
    t2 = t
    for _ in range(40):
        t2 = evaporate(t2, rate=0.5)
        deposit(t2, "A")                 # A keeps getting used
    ok["a reinforced item persists"] = ("A" in t2)
    ok["an abandoned item decays below the floor and is forgotten"] = ("B" not in t2)
    # pure evaporation shrinks values monotonically
    e1 = evaporate({"X": 1.0}, 0.5)
    e2 = evaporate(e1, 0.5)
    ok["evaporation strictly shrinks strength"] = (e1["X"] == 0.5 and e2["X"] == 0.25)
    # total evaporation eventually forgets everything
    tt = {"Z": 1.0}
    for _ in range(80):
        tt = evaporate(tt, 0.5)
    ok["enough evaporation forgets everything"] = (tt == {})
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("stigmergy is a library: from stigmergy import deposit, evaporate, rank")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
