"""anneal - simulated annealing: escape local optima by accepting worse moves while 'hot' (backs anneal).

Fascination: metallurgy. Cool a metal slowly and its atoms settle into a low-energy crystal; cool it fast and
they freeze into a flawed local arrangement. Optimization has the same trap - greedy hill-climbing freezes at
the first local optimum it reaches. Annealing accepts an occasional WORSE move early (high 'temperature'),
exploring across barriers, then cools so moves become greedy, settling into a deep optimum a hill-climber
could never reach. Pure stdlib. (Minimizes `energy`; negate it to maximize.)

    from anneal import anneal
    python anneal.py --selftest   # 6/6; proves annealing escapes a local min that greedy gets stuck in
"""
from __future__ import annotations

import math
import random
import sys


def anneal(x0, energy, neighbor, steps: int = 2000, t0: float = 5.0, cooling: float = 0.995, seed: int = 0) -> dict:
    """Minimize `energy` from start `x0`. `neighbor(x, rng)` proposes a nearby candidate. A worse candidate is
    accepted with probability exp(-dE/T); T starts at t0 and multiplies by `cooling` each step. Returns the best
    state found and its energy (plus the start energy, so you can see the improvement)."""
    rng = random.Random(seed)
    cur, ce = x0, energy(x0)
    best, be = cur, ce
    T = t0
    for _ in range(steps):
        cand = neighbor(cur, rng)
        cae = energy(cand)
        dE = cae - ce
        if dE <= 0 or rng.random() < math.exp(-dE / max(T, 1e-12)):
            cur, ce = cand, cae
            if ce < be:
                best, be = cur, ce
        T *= cooling
    return {"best": best, "energy": be, "start_energy": energy(x0)}


# Two Gaussian wells: a SHALLOW local min at 3 (depth ~3) and a DEEP global min at 17 (depth ~8), with only a
# modest barrier (~height 3) on the near-flat plateau between them - crossable while hot, a wall to greedy.
def _landscape(x):
    return -8.0 * math.exp(-((x - 17) ** 2) / 8.0) - 3.0 * math.exp(-((x - 3) ** 2) / 8.0)


def _neighbor(x, rng):
    return min(20, max(0, x + rng.choice((-1, 1))))


def _selftest() -> bool:
    ok = {}
    # annealing (hot start) should cross the barrier and find the deep basin near 17 (energy ~ -8)
    hot = anneal(0, _landscape, _neighbor, steps=6000, t0=5.0, cooling=0.999, seed=1)
    ok["annealing reaches the DEEP global basin (x near 17)"] = (14 <= hot["best"] <= 20)
    ok["its energy beats the local minimum (< -5)"] = (hot["energy"] < -5)
    # a 'frozen' run (tiny temperature = greedy) gets stuck at the shallow local min near 3
    cold = anneal(0, _landscape, _neighbor, steps=6000, t0=1e-9, cooling=0.999, seed=1)
    ok["a frozen/greedy run gets stuck at the local min (x near 3)"] = (0 <= cold["best"] <= 6)
    ok["annealing strictly beats the frozen run"] = (hot["energy"] < cold["energy"])
    ok["reports the improvement vs the start"] = (hot["energy"] < hot["start_energy"])
    ok["deterministic given the seed"] = (anneal(0, _landscape, _neighbor, 6000, 5.0, 0.999, 1) == hot)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  annealed x={hot['best']} E={hot['energy']:.1f}   frozen x={cold['best']} E={cold['energy']:.1f}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("anneal is a library: from anneal import anneal")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
