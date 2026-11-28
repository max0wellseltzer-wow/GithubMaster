---
name: red-queen
description: Competitive coevolution of two populations (strategies vs adversarial environments, models vs test generators) with a hall of fame of past champions sampled as opponents to stop cycling, plus a master-tournament matrix that scores every champion against every past opponent champion and calls the run cycling, progress or stalled. Use this whenever Max evolves strategies against adversaries or stress scenarios, wants an arms race between a solver and a test generator, asks whether a coevolving system is really improving or just chasing its own tail, or sees champions that beat the latest opponent but lose to old ones (paper-only research). Pairs with evolution-arena, self-attacking-referee, plant-the-bug and reproductive-strategy.
---

# red-queen

Seed: **competition x exchange**. Two populations evolve against each other, each one the other's environment. That is the Red Queen of Van Valen (1973), running to stay in place. The failure mode is **cycling**. In an intransitive game (rock-paper-scissors), each new champion beats the opponents of the moment, and an opponent the system had already beaten beats it again. The fitness numbers go up and nothing is learned. Rosin & Belew 1997 ("New Methods for Competitive Coevolution", *Evolutionary Computation* 5(1)) fixed this with a **hall of fame**: keep every generation's champion, and also score each individual against champions sampled from the opponent's hall. Forgetting an old lesson then costs fitness. Cliff & Miller (1995) supplied the diagnostic, the **master tournament**: score every champion against every opponent champion, past and future.

## The tool (ships with this skill)

`redqueen.py` - pure stdlib, seeded, selftest 8/8 (about 20 s):

```
from redqueen import coevolve, master_tournament, diagnose
run = coevolve(payoff, init_a, mutate_a, init_b=None, mutate_b=None, generations=60, pop_size=20,
               hall_of_fame=True, hof_samples=15, hof_aggregate="min", hof_weight=0.75, seed=0)
d = diagnose(run["champs_a"], run["champs_b"], payoff)   # verdict cycling / progress / stalled
d["matrix"], d["worst_vs_past"], d["mean_vs_past"], d["cycling_rate"]
python redqueen.py --selftest
```

- `payoff(a, b)` is A's score against B. The game is zero-sum: B is selected on `-payoff`. `init(rng)` and `mutate(g, rng)` define the genomes. With one pair given, both populations use it.
- **Cycling** means a champion beats the last `window` opponent champions but loses (by more than `margin`) to an older one. **Progress** means the worst score against all past champions rises, or is already close to 0 or better.
- **Hall aggregation.** `"mean"` is Rosin & Belew's original: the average over sampled past champions. `"min"`, the default, scores an individual by its worst result against the sample. The selftest shows why the default is `min`. In a purely intransitive game, every strategy averages about 0 against a balanced hall, so an averaged hall cannot stop cycling (cycling rate 0.55 averaged vs 0.58 plain). The worst-case hall drops cycling to 0.06 and lifts the worst score against past champions from -0.84 to -0.05, near the Nash value 0. A transitive game (bigger number wins) shows progress with or without the hall.

## Uses and limits

Use it for strategy vs adversarial-market generators, a detector vs a planted-bug generator, or a sizing rule vs stress scenarios. Run `diagnose` on any coevolutionary or self-play loop before trusting its rising fitness. A cycling verdict means the loop is chasing its own tail. The hall costs `hof_samples` extra games per individual per generation. A worst-case hall pushes toward robust, Nash-like play rather than exploiting the current opponent. That is the right choice when the opponent set is unknown, and over-cautious when it is known. The verdict comes from A's side of the matrix, so call `diagnose(champs_b, champs_a, lambda b, a: -payoff(a, b))` for B's side. Paper-only.
