"""levy_flight - search with many short steps and rare long jumps, to cover ground local search can't (backs levy-flight).

Fascination: Levy flights. Albatrosses, sharks, and foraging bees don't search by small random steps (Brownian
motion) - they take mostly short moves with occasional long jumps drawn from a heavy-tailed distribution, which
provably covers more new ground. The same step-size strategy beats a local (small-step) walk at escaping a
basin and finding a distant optimum. This provides the heavy-tailed step and a simple Levy-walk explorer that
tracks the best point seen. Pure stdlib. (The step-size lever; anneal is the accept-worse lever - different
escapes from the same trap.)

    from levy_flight import levy_step, levy_search
    python levy_flight.py --selftest   # 6/6; the Levy walk reaches a distant optimum a Brownian walk misses
"""
from __future__ import annotations

import math
import random
import sys


def levy_step(rng, scale: float = 1.0, alpha: float = 1.5) -> float:
    """A heavy-tailed step: mostly small, occasionally very large (power-law tail, exponent alpha). Inverse-
    transform of a Pareto magnitude with a random sign."""
    u = rng.random() or 1e-12
    mag = scale * u ** (-1.0 / alpha)
    return mag if rng.random() < 0.5 else -mag


def _walk(x0, energy, lo, hi, step_fn, steps, rng):
    cur = x0
    best, be = cur, energy(cur)
    for _ in range(steps):
        cur = min(hi, max(lo, cur + step_fn(rng)))
        e = energy(cur)
        if e < be:
            best, be = cur, e
    return best, be


def levy_search(x0, energy, lo, hi, steps: int = 500, seed: int = 0, scale: float = 1.0, alpha: float = 1.5) -> dict:
    """A Levy walk over [lo, hi] tracking the best (lowest-energy) point seen. The long jumps do the exploring."""
    rng = random.Random(seed)
    best, be = _walk(x0, energy, lo, hi, lambda r: levy_step(r, scale, alpha), steps, rng)
    return {"best": best, "energy": be}


def _selftest() -> bool:
    ok = {}
    # two wells on [0,100]: a shallow local min at 10 (start here) and the DEEP global min at 90
    def E(x):
        return -10 * math.exp(-((x - 90) ** 2) / 40.0) - 3 * math.exp(-((x - 10) ** 2) / 40.0)
    # Levy walk: heavy-tailed jumps reach the far basin
    lv = levy_search(10.0, E, 0, 100, steps=800, seed=1, scale=1.0, alpha=1.3)
    ok["the Levy walk reaches the distant global basin (near 90)"] = (80 <= lv["best"] <= 100)
    ok["its energy is the deep one (< -5)"] = (lv["energy"] < -5)
    # a Brownian walk with small steps from 10 tends to stay local and miss 90
    rng = random.Random(1)
    bb, be = _walk(10.0, E, 0, 100, lambda r: r.gauss(0, 0.6), steps=800, rng=rng)
    ok["a small-step Brownian walk stays near the local min (<40)"] = (bb < 40)
    ok["the Levy walk strictly beats the Brownian walk"] = (lv["energy"] < be)
    # the heavy tail really does produce occasional large jumps
    r = random.Random(2)
    steps = [abs(levy_step(r)) for _ in range(2000)]
    ok["the step distribution is heavy-tailed (max >> median)"] = (max(steps) > 20 * sorted(steps)[1000])
    ok["deterministic given the seed"] = (levy_search(10.0, E, 0, 100, 800, 1, 1.0, 1.3) == lv)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  Levy best={lv['best']:.1f} E={lv['energy']:.2f}   Brownian best={bb:.1f} E={be:.2f}")
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("levy_flight is a library: from levy_flight import levy_step, levy_search")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
