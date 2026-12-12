---
name: evolution-arena
description: Run Max's evolution protocol as a real generations loop over a population of numeric genomes (strategy parameters, weights, thresholds) - competition (tournament selection), death (elimination except elites), sex (blend crossover), mutation (Gaussian) - with every knob a named, validated DIAL (population, generations, tournament size, elitism, crossover rate, mutation rate and size, seed) echoed into the result, and an optional HOLDOUT fitness whose gap exposes a champion that only exploited the training data. Use this whenever Max asks to evolve, breed or select parameters/strategies/configs by survival of the fittest, wants a genetic algorithm, or tunes many continuous knobs at once (paper-only research). Pairs with mutation-forge, anneal, broadcast-spawn, cross-breed, walk-forward-split and pbo-overfit.
---

# evolution-arena

Max, 2026-10-07: *"competition and elimination to simulate survival of the fitest/death … networking and permanent exchanges of all kinds to simulate sex, and innovation. You will also simulate mutations."* This is that protocol as a runnable loop. The dials are the settings panel: Max's math work used a `method_mutation` dial, and every run here records its dials, so it can be reproduced exactly.

## The tool (ships with this skill)

`arena.py` - pure stdlib, selftest 9/9:

```
from arena import Dials, evolve
res = evolve(fitness, bounds=[(-5, 5)] * 3, dials=Dials(population=40, generations=60, mutation_rate=0.2),
             holdout=holdout_fitness)
res["best"], res["best_fitness"], res["history"], res["holdout_gap"], res["dials"]
```

- The selftest shows each part pulling its weight. Elitism means the champion never gets worse. Rastrigin's local optima get escaped. With no crossover and no mutation there is no improvement past generation one. A training-only quirk is exposed by the holdout gap.

## Memetic search (merged from memetic-search)

`Dials(local_search_steps=k, lamarckian=...)`: after breeding, every child hill-climbs for `k` steps (Gaussian probes of size `mutation_sigma`, keep only improvements). Lamarckian (`True`) writes the improved genome back, so acquired gains are inherited. Baldwinian (`False`) keeps the bred genome and only uses the learned fitness for selection, so learning steers which genomes survive without changing them (Hinton & Nowlan 1987). Default `0` is off, and then the run is bit-identical to before. Each step costs one fitness evaluation per child. The selftest freezes crossover and mutation: Lamarckian learning still improves the population, Baldwinian learning cannot.

## Drift check (merged from genetic-drift)

`drift_check(N, G, s, trials, p0, seed)` runs Wright-Fisher sampling in a haploid population of size N for G generations. It reports how often a neutral variant takes over versus one with advantage `s`, next to Kimura's fixation probability (from memory - verify against Kimura 1962). It answers "with this population size, can selection even tell?". When |N*s| is below 1, drift swamps selection: a small population in a GA, or a few dozen trials of a strategy, cannot tell a small real edge from luck. Selftest at N=50: s=0.1 fixes 0.167 vs neutral 0.018 (Kimura 0.181), and s=0.002 cannot be told apart.

## Uses and limits

Fitness is maximised. A GA tunes whatever the fitness rewards, including overfitting: evolving a strategy on one backtest is a search with many trials. Always pass a holdout (`walk-forward-split`) and judge the champion with `deflated-sharpe` / `pbo-overfit` before believing it. Genomes are numeric. For structured things (skills, prompts) use `cross-breed` and `broadcast-spawn`. Paper-only.
