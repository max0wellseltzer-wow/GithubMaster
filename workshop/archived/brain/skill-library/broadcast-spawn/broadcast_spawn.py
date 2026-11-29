"""broadcast_spawn - release many candidates, keep only what fertilizes, report the rate (backs broadcast-spawn).

Reproduction here is coral mass spawning: release a huge number of gametes into the current and let the few
that fertilize become offspring - quantity plus a brutal filter. It is the fitness front-end to cross-breed's skill_soup:
generate many candidates, pass each through a fertilization gate, keep the viable ones, and report the
fertilization RATE (a low rate is information - the gate is strict or the gametes are poor). Pure stdlib.

    from broadcast_spawn import broadcast, spawn
    python broadcast_spawn.py --selftest   # 6/6; a gate that accepts none yields none, with an honest rate
"""
from __future__ import annotations

import random
import sys


def broadcast(gametes, fertilize) -> dict:
    """Filter a pre-made population: keep gametes for which fertilize(g) is true. Reports the rate."""
    gametes = list(gametes)
    viable = [g for g in gametes if fertilize(g)]
    n = len(gametes)
    return {"viable": viable, "spawned": n, "fertilized": len(viable),
            "rate": round(len(viable) / n, 4) if n else 0.0}


def spawn(gen, fertilize, n: int = 1000, seed: int = 0) -> dict:
    """Generate n gametes via gen(rng), then broadcast them through the fertilization gate."""
    rng = random.Random(seed)
    return broadcast([gen(rng) for _ in range(n)], fertilize)


def _selftest() -> bool:
    ok = {}
    r = broadcast(range(100), lambda g: g % 2 == 0)
    ok["keeps only what fertilizes (evens)"] = (r["fertilized"] == 50 and all(g % 2 == 0 for g in r["viable"]))
    ok["reports the fertilization rate"] = (r["rate"] == 0.5 and r["spawned"] == 100)
    # a gate nothing passes -> none viable, rate 0 (honest, not an error)
    r2 = broadcast(range(1, 100, 2), lambda g: g % 2 == 0)   # all odd, gate wants even
    ok["a gate nothing passes yields NONE, rate 0"] = (r2["fertilized"] == 0 and r2["rate"] == 0.0)
    # generative form: spawn random ints, keep the big ones
    r3 = spawn(lambda rng: rng.randint(0, 99), lambda g: g >= 90, n=1000, seed=1)
    ok["spawn generates then filters"] = (r3["spawned"] == 1000 and all(g >= 90 for g in r3["viable"]))
    ok["rate is roughly the gate's probability (~0.10)"] = (0.05 <= r3["rate"] <= 0.15)
    ok["deterministic given the seed"] = (spawn(lambda rng: rng.randint(0, 99), lambda g: g >= 90,
                                                n=1000, seed=1)["fertilized"] == r3["fertilized"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("broadcast_spawn is a library: from broadcast_spawn import broadcast, spawn")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
