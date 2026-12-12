"""osteogenesis - strengthen what's loaded, resorb what isn't, until structure matches use (part of the stigmergy skill).

Fascination: Wolff's law. Bone is not static - it deposits material where it is stressed and resorbs it where
it isn't, so an astronaut's unloaded bones thin while a tennis player's racket arm thickens. The structure
remodels to MATCH the load. As a tool this is a bidirectional adaptive weighting: loaded elements grow each
cycle, unloaded ones shrink toward zero, so over cycles the weights converge to the shape of the load map -
reinforcing what's used and letting the unused wither. Pure stdlib.

    from osteogenesis import remodel, remodel_cycles
    python osteogenesis.py --selftest   # 6/6; loaded elements strengthen, unloaded ones resorb toward zero
"""
from __future__ import annotations

import sys


def remodel(weights: dict, load: dict, deposit: float = 0.2, resorb: float = 0.1) -> dict:
    """One remodeling cycle: an element under load (load>0) deposits (grows by deposit*load); an unloaded
    element resorbs (shrinks by the resorb fraction toward 0). Returns new weights."""
    new = {}
    for k, w in weights.items():
        lo = load.get(k, 0)
        new[k] = w + deposit * lo if lo > 0 else max(0.0, w * (1 - resorb))
    return new


def remodel_cycles(weights: dict, load: dict, cycles: int, deposit: float = 0.2, resorb: float = 0.1) -> dict:
    w = dict(weights)
    for _ in range(cycles):
        w = remodel(w, load, deposit, resorb)
    return w


def _selftest() -> bool:
    ok = {}
    w0 = {"loaded_a": 1.0, "loaded_b": 1.0, "idle_c": 1.0}
    load = {"loaded_a": 1.0, "loaded_b": 1.0}   # c carries no load
    w1 = remodel(w0, load)
    ok["a loaded element grows in one cycle"] = (w1["loaded_a"] > 1.0)
    ok["an unloaded element shrinks in one cycle"] = (w1["idle_c"] < 1.0)
    wN = remodel_cycles(w0, load, cycles=100)
    ok["the unloaded element resorbs toward zero"] = (wN["idle_c"] < 0.01)
    ok["the loaded elements strengthen over cycles"] = (wN["loaded_a"] > 5.0)
    # a fully loaded structure: everything strengthens, nothing resorbs
    full = remodel_cycles(w0, {"loaded_a": 1, "loaded_b": 1, "idle_c": 1}, cycles=10)
    ok["a fully loaded structure has no resorption"] = all(v > 1.0 for v in full.values())
    # heavier load deposits faster
    heavy = remodel({"x": 1.0}, {"x": 5.0})
    light = remodel({"x": 1.0}, {"x": 1.0})
    ok["heavier load strengthens faster"] = (heavy["x"] > light["x"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("osteogenesis is a library: from osteogenesis import remodel, remodel_cycles")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
