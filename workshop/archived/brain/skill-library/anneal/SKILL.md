---
name: anneal
description: Optimize by simulated annealing - accept some worse moves while 'hot', then cool down - so the search escapes the local optimum that greedy hill-climbing freezes in. Use this whenever Max optimizes/tunes something with many local optima, a greedy or mutation search got stuck in a mediocre answer, a layout/schedule/assignment/route needs global optimization, or asks to "find the best X" where the landscape is bumpy. Pairs with mutation-forge (greedy) and pre-register.
---

# anneal

Cool molten metal slowly and its atoms settle into a flawless low-energy crystal; cool it fast and they freeze with defects. Search has the identical trap: greedy descent freezes at the first optimum it falls into. Annealing borrows the fix - stay "hot" at first (accept occasional worse moves, so you can climb out of a shallow basin and cross a barrier), then cool so moves become greedy and you settle into a deep optimum a hill-climber could never reach.

## The tool (ships with this skill)

`anneal.py` - pure stdlib, deterministic, selftest 6/6:

```
from anneal import anneal
r = anneal(x0, energy, neighbor, steps=2000, t0=5.0, cooling=0.995, seed=0)
# energy(x) -> number to MINIMIZE (negate to maximize); neighbor(x, rng) -> a nearby candidate
python anneal.py --selftest   # shows annealing reach x=17 (E=-8) where greedy freezes at x=3 (E=-3)
```

- **t0** (starting temperature) sets how freely it explores; **cooling** (<1) sets how fast it greedies up. Too cold or too fast = greedy (gets stuck); too hot or too slow = a random walk (wastes steps).

## When to reach for it vs mutation-forge

If the landscape is smooth/unimodal, greedy `mutation-forge` is faster. Reach for `anneal` when the answer space has many local optima and a greedy search keeps landing in mediocre ones - scheduling, assignment, layout, routing, feature-subset selection. As always, an in-sample optimum is a lead: if `energy` is estimated from data, guard against overfitting (a held-out check, as in `mutation-forge`) and promote any winner through `pre-register` + `forward-score`.
