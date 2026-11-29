---
name: levy-flight
description: Search or explore with mostly short steps and rare long jumps (a heavy-tailed step distribution), which covers far more ground and escapes a basin that a small-step local search cannot. Use this whenever Max optimizes/explores a space where local search keeps getting stuck near the start, wants better coverage of a wide domain, needs to find a distant optimum, or asks for an explorer that doesn't just creep around. Pairs with anneal (the accept-worse lever) and mutation-forge (greedy local).
---

# levy-flight

Albatrosses, sharks, and foraging bees don't search by small random steps - they take many short moves and occasional long jumps drawn from a heavy-tailed distribution, which provably covers more new ground than Brownian motion. The same step-size strategy is a powerful explorer: the rare long jumps leap out of the basin you started in and land far away, so you discover a distant optimum a small-step walk would never reach in the time available.

## The tool (ships with this skill)

`levy_flight.py` - pure stdlib, deterministic, selftest 6/6:

```
from levy_flight import levy_step, levy_search
r = levy_search(x0, energy, lo, hi, steps=500, seed=0, scale=1.0, alpha=1.5)   # {best, energy}
python levy_flight.py --selftest   # the Levy walk reaches x=90 (E=-10); a Brownian walk stays stuck at x=10 (E=-3)
```

- **alpha** sets the tail: smaller alpha = fatter tail = more frequent big jumps (more exploration); **scale** sets the typical small step.

## levy-flight vs anneal

Both escape a local optimum, by different levers. `levy-flight` changes the STEP SIZE (heavy-tailed jumps reach far places); `anneal` changes ACCEPTANCE (it tolerates worse moves while hot). They compose - a heavy-tailed proposal inside an annealing accept rule is a strong global optimizer. Use `levy-flight` when the issue is reach (the optimum is far and local steps can't get there); use `anneal` when the issue is barriers (you need to climb out of a well); use greedy `mutation-forge` when the landscape is smooth. As always, an optimum found by scanning is a lead - promote it through `pre-register` + `forward-score` if it will be acted on.
