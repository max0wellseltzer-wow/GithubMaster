"""mutate_forge - mutation + selection (directed evolution) with an overfitting guard (backs mutation-forge).

Reproduction here is mutation under selection: copy the current best with small random changes, keep the
child only if it is fitter, repeat. The catch nature does not face but we do: a child that fits the TRAIN
world better may fit the HOLDOUT world worse (overfitting). So every evolved best is checked against a
holdout fitness, and flagged if it improved on train while not improving out-of-sample. Pure stdlib.

    from mutate_forge import evolve
    python mutate_forge.py --selftest    # 5/5; finds a known optimum, and FLAGS an overfit when train!=holdout
"""
from __future__ import annotations

import random
import sys


def evolve(x0, fitness, steps: int = 400, sigma: float = 0.3, seed: int = 0, holdout=None) -> dict:
    """Hill-climb by mutation: mutate the current best (gaussian, scale sigma), keep if fitter, `steps` times.
    Returns best vector, its train fitness, whether it improved, and (if a holdout fitness is given) the
    holdout fitness and an overfit flag (train improved but holdout did not)."""
    rng = random.Random(seed)
    best = list(x0)
    bf = fitness(best)
    start = bf
    for _ in range(steps):
        cand = [v + rng.gauss(0, sigma) for v in best]
        cf = fitness(cand)
        if cf > bf:
            best, bf = cand, cf
    res = {"best": best, "fitness": bf, "improved": bf > start, "steps": steps}
    if holdout is not None:
        res["holdout_fitness"] = holdout(best)
        res["overfit_flag"] = bool(bf > start and holdout(best) <= holdout(x0))
    return res


def _selftest() -> bool:
    ok = {}
    # 1) finds a known optimum: max of -(x-3)^2 is at x=3
    r = evolve([0.0], lambda v: -((v[0] - 3.0) ** 2), steps=600, sigma=0.3, seed=1)
    ok["finds the optimum (x -> 3)"] = abs(r["best"][0] - 3.0) < 0.5
    ok["reports improvement"] = r["improved"] is True
    # 2) a 2-D optimum at (1,-2)
    r2 = evolve([0.0, 0.0], lambda v: -((v[0] - 1) ** 2 + (v[1] + 2) ** 2), steps=1500, sigma=0.3, seed=2)
    ok["finds a 2-D optimum (1,-2)"] = (abs(r2["best"][0] - 1) < 0.5 and abs(r2["best"][1] + 2) < 0.5)
    # 3) overfit guard: train optimum at 3, holdout optimum at 0 -> evolving on train worsens holdout -> FLAG
    r3 = evolve([0.0], lambda v: -((v[0] - 3.0) ** 2), steps=600, sigma=0.3, seed=3,
                holdout=lambda v: -((v[0] - 0.0) ** 2))
    ok["overfit FLAGGED when train and holdout disagree"] = r3["overfit_flag"] is True
    # 4) no false overfit flag when train and holdout AGREE (same optimum)
    r4 = evolve([0.0], lambda v: -((v[0] - 3.0) ** 2), steps=600, sigma=0.3, seed=4,
                holdout=lambda v: -((v[0] - 3.0) ** 2))
    ok["no overfit flag when train and holdout AGREE"] = r4["overfit_flag"] is False
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  1-D best={r['best'][0]:.3f}; overfit-case flag={r3['overfit_flag']}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("mutate_forge is a library: from mutate_forge import evolve")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
