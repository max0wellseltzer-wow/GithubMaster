"""arena - Max's 2026-10-07 evolution protocol as a runnable loop (backs the evolution-arena skill).

"competition and elimination to simulate survival of the fittest/death ... exchanges of all kinds to simulate sex,
and innovation. You will also simulate mutations."  A population of numeric genomes competes on a fitness
function each generation: tournament selection (competition), elimination of all but the elite and the selected
(death), blend crossover between two parents (sex), Gaussian mutation (mutation). Every knob is a named DIAL
(the dial-registry idea), echoed into the result so a run can be reproduced exactly.

A HOLDOUT fitness (optional) scores the final champion on data it never competed on; the gap between train and
holdout is the overfit warning - the same lesson as mutation-forge.

    from arena import Dials, evolve
    res = evolve(fitness, bounds=[(-5, 5)] * 3, dials=Dials(population=40, generations=60), holdout=None)
    res["best"], res["best_fitness"], res["history"], res["holdout_gap"], res["dials"]
    Dials(local_search_steps=5, lamarckian=True)     # memetic search (Baldwinian when lamarckian=False)
    from arena import drift_check
    drift_check(N=50, G=300, s=0.01)                 # can selection even tell at this population size?
    python arena.py --selftest
"""
from __future__ import annotations

import math
import random
import sys
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Dials:
    population: int = 40
    generations: int = 60
    tournament_k: int = 3          # competition size; larger = harsher selection pressure
    elitism: int = 2               # survivors copied unchanged (the best never dies)
    crossover_rate: float = 0.9    # chance a child is bred from two parents (else cloned)
    blend_alpha: float = 0.5       # BLX-alpha: how far a child may land outside its parents
    mutation_rate: float = 0.2     # chance each gene mutates
    mutation_sigma: float = 0.1    # mutation size, as a fraction of each gene's range
    seed: int = 0
    local_search_steps: int = 0    # memetic: hill-climbing steps each child takes after breeding (0 = off)
    lamarckian: bool = False       # True: the improved genome is written back; False (Baldwinian): only its fitness counts

    def validate(self):
        if self.population < 4 or self.generations < 1:
            raise ValueError("need population >= 4 and generations >= 1")
        if self.local_search_steps < 0:
            raise ValueError("local_search_steps must be >= 0")
        if not (1 <= self.tournament_k <= self.population) or not (0 <= self.elitism < self.population):
            raise ValueError("tournament_k must be in [1, population] and elitism in [0, population)")
        for name in ("crossover_rate", "mutation_rate"):
            if not 0.0 <= getattr(self, name) <= 1.0:
                raise ValueError(f"{name} must be a probability in [0, 1]")
        if self.mutation_sigma < 0 or self.blend_alpha < 0:
            raise ValueError("mutation_sigma and blend_alpha must be >= 0")


def evolve(fitness, bounds, dials: Dials = Dials(), holdout=None) -> dict:
    """Maximise fitness(genome) over genomes inside bounds [(lo, hi), ...]."""
    dials.validate()
    if not bounds or any(lo >= hi for lo, hi in bounds):
        raise ValueError("bounds must be a non-empty list of (lo, hi) with lo < hi")
    rng = random.Random(f"arena/{dials.seed}")
    clip = lambda g: [min(hi, max(lo, x)) for x, (lo, hi) in zip(g, bounds)]
    pop = [[rng.uniform(lo, hi) for lo, hi in bounds] for _ in range(dials.population)]
    learned = [None] * len(pop)        # Baldwinian: the fitness a genome reached by learning (None = its own fitness)
    history = []
    for _ in range(dials.generations):
        scored = sorted(((fitness(g) if lf is None else lf, g) for g, lf in zip(pop, learned)),
                        key=lambda t: t[0], reverse=True)
        history.append(scored[0][0])
        nxt = [list(g) for _, g in scored[:dials.elitism]]
        nxt_learned = [f if (dials.local_search_steps and not dials.lamarckian) else None
                       for f, _ in scored[:dials.elitism]]
        pick = lambda: max(rng.sample(scored, dials.tournament_k), key=lambda t: t[0])[1]
        while len(nxt) < dials.population:
            a = pick()
            if rng.random() < dials.crossover_rate:
                b = pick()
                child = []
                for x, y in zip(a, b):
                    lo_, hi_ = min(x, y), max(x, y)
                    span = hi_ - lo_
                    child.append(rng.uniform(lo_ - dials.blend_alpha * span, hi_ + dials.blend_alpha * span))
            else:
                child = list(a)
            child = [x + rng.gauss(0, dials.mutation_sigma * (hi - lo)) if rng.random() < dials.mutation_rate else x
                     for x, (lo, hi) in zip(child, bounds)]
            child = clip(child)
            lf = None
            if dials.local_search_steps:            # memetic: a lifetime of hill-climbing
                g, f = child, fitness(child)
                for _ in range(dials.local_search_steps):
                    cand = clip([x + rng.gauss(0, dials.mutation_sigma * (hi - lo)) for x, (lo, hi) in zip(g, bounds)])
                    fc = fitness(cand)
                    if fc > f:
                        g, f = cand, fc
                if dials.lamarckian:
                    child = g                         # acquired improvement is inherited
                else:
                    lf = f                            # Baldwin: genome unchanged, learned fitness is selected on
            nxt.append(child)
            nxt_learned.append(lf)
        pop, learned = nxt, nxt_learned
    final = max(((fitness(g), g) for g in pop), key=lambda t: t[0])
    history.append(final[0])
    out = {"best": final[1], "best_fitness": final[0], "history": history, "dials": asdict(dials),
           "holdout_fitness": None, "holdout_gap": None}
    if holdout is not None:
        h = holdout(final[1])
        out.update(holdout_fitness=h, holdout_gap=final[0] - h)
    return out


def _binomial(rng, n, p):
    """Exact inverse-transform binomial draw when the expected count is small, normal approximation otherwise
    (stdlib random has no binomial before 3.12; this keeps runs identical across Python versions)."""
    if p <= 0.0:
        return 0
    if p >= 1.0:
        return n
    if p > 0.5:
        return n - _binomial(rng, n, 1.0 - p)
    if n * p < 30:
        u, k, pmf = rng.random(), 0, (1.0 - p) ** n
        cdf = pmf
        while u > cdf and k < n:
            pmf *= (n - k) / (k + 1) * p / (1.0 - p)
            k += 1
            cdf += pmf
        return k
    return min(n, max(0, round(rng.gauss(n * p, math.sqrt(n * p * (1.0 - p))))))


def drift_check(N: int, G: int, s: float, trials: int = 2000, p0=None, seed: int = 0) -> dict:
    """Wright-Fisher (haploid, population N, G generations): how often does a NEUTRAL variant starting at p0
    (default one copy, 1/N) take over, versus one with selective advantage s?  "With this population size, can
    selection even tell?"  Kimura's fixation probability u = (1 - e^(-2 N s p0)) / (1 - e^(-2 N s)) is printed
    alongside (from memory - verify against Kimura 1962 / Gillespie 'Population Genetics' ch. 3; it is the
    diffusion approximation, Ne = N)."""
    if N < 2 or G < 1 or trials < 1 or s <= -1.0:
        raise ValueError("need N >= 2, G >= 1, trials >= 1 and s > -1")
    p0 = 1.0 / N if p0 is None else p0
    if not 0.0 < p0 < 1.0:
        raise ValueError("p0 must be in (0, 1)")
    rng = random.Random(f"arena/drift/{seed}")

    def fix_rate(sel):
        fixed = 0
        for _ in range(trials):
            k = max(1, round(p0 * N))
            for _ in range(G):
                p = k / N
                k = _binomial(rng, N, p * (1.0 + sel) / (1.0 + p * sel))
                if k in (0, N):
                    break
            fixed += k == N
        return fixed / trials

    neutral, selected = fix_rate(0.0), fix_rate(s)
    se = math.sqrt(max(neutral * (1 - neutral), selected * (1 - selected), 1.0 / trials) / trials)
    kimura = p0 if s == 0 else (-math.expm1(-2 * N * s * p0)) / (-math.expm1(-2 * N * s))
    tell = abs(N * s) > 1.0 and abs(selected - neutral) > 2.0 * math.sqrt(2.0) * se
    return {"N": N, "G": G, "s": s, "p0": p0, "trials": trials, "neutral_fix": neutral, "selected_fix": selected,
            "kimura_fix": kimura, "Ns": N * s, "selection_visible": tell,
            "verdict": ("selection can tell" if tell else "drift dominates - selection cannot tell at this N")}


def _selftest() -> bool:
    ok = {}
    sphere = lambda g: -sum(x * x for x in g)                      # maximum 0 at the origin
    r = evolve(sphere, [(-5, 5)] * 3, Dials(population=40, generations=80, seed=1))
    ok["finds the optimum of a smooth landscape (best > -1e-3)"] = r["best_fitness"] > -1e-3
    ok["elitism: the champion never gets worse"] = all(b >= a - 1e-15 for a, b in zip(r["history"], r["history"][1:]))
    rast = lambda g: -(10 * len(g) + sum(x * x - 10 * math.cos(2 * math.pi * x) for x in g))
    r2 = evolve(rast, [(-5.12, 5.12)] * 2, Dials(population=60, generations=120, seed=2))
    ok["escapes local optima on Rastrigin (best > -1.0)"] = r2["best_fitness"] > -1.0
    frozen = evolve(sphere, [(-5, 5)] * 3, Dials(population=20, generations=40, crossover_rate=0.0,
                                                 mutation_rate=0.0, seed=3))
    ok["no sex and no mutation: no innovation beyond the first generation"] = frozen["history"][-1] == frozen["history"][0]
    same = evolve(sphere, [(-5, 5)] * 3, Dials(population=40, generations=80, seed=1))
    ok["dials + seed reproduce the run exactly"] = same["best"] == r["best"] and same["dials"] == r["dials"]
    noisy = evolve(lambda g: sphere(g) + (50.0 if g[0] > 4.5 else 0.0), [(-5, 5)] * 3,   # a quirk worth exploiting
                   Dials(population=40, generations=60, seed=4), holdout=sphere)
    ok["holdout exposes a champion that exploited a training quirk"] = noisy["holdout_gap"] > 1.0
    try:
        evolve(sphere, [(-1, 1)], Dials(mutation_rate=1.5))
        ok["planted bad dial (probability 1.5) is rejected"] = False
    except ValueError:
        ok["planted bad dial (probability 1.5) is rejected"] = True
    frz = dict(population=20, generations=15, crossover_rate=0.0, mutation_rate=0.0, seed=5)
    lam = evolve(sphere, [(-5, 5)] * 3, Dials(local_search_steps=5, lamarckian=True, **frz))
    bal = evolve(sphere, [(-5, 5)] * 3, Dials(local_search_steps=5, lamarckian=False, **frz))
    base = evolve(sphere, [(-5, 5)] * 3, Dials(**frz))
    ok["memetic: Lamarckian learning is inherited, Baldwinian learning is not (frozen genomes)"] = (
        lam["best_fitness"] > base["best_fitness"] + 0.5 and bal["best_fitness"] <= base["best_fitness"] + 1e-12)
    strong, weak = drift_check(50, 300, 0.1, trials=1500, seed=1), drift_check(50, 300, 0.002, trials=1500, seed=1)
    ok["drift_check: Ns=5 selection is visible, Ns=0.1 is drowned by drift"] = (
        strong["selection_visible"] and not weak["selection_visible"]
        and abs(strong["neutral_fix"] - 1 / 50) < 0.015 and abs(strong["selected_fix"] - strong["kimura_fix"]) < 0.05)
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
