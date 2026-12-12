---
name: mutation-forge
description: Evolve a parameter set, config, or candidate by mutation and selection - mutate the current best, keep the child only if it is fitter, repeat - with a built-in overfitting guard that checks every evolved winner against a holdout and flags it when it improved on the training objective but not out-of-sample. Use this whenever Max wants to tune, optimize, hill-climb, or evolve parameters/weights/thresholds, search a configuration space, or asks "find the best settings for X" - and especially when there is a real risk of overfitting the search. Pairs with signal-nulls and pre-register.
---

# mutation-forge

Mutation under selection is the simplest reproduction that improves: copy the best with small random changes, keep the child only if it is fitter, repeat. It is powerful and it is dangerous for the same reason - it will relentlessly fit whatever you point it at, including noise. So the forge bakes in the honesty: every evolved winner is checked against a HOLDOUT objective, and flagged if it won on training but not out-of-sample.

## The tool (ships with this skill)

`mutate_forge.py` - pure stdlib, deterministic, selftest 5/5:

```
from mutate_forge import evolve
r = evolve(x0, fitness, steps=400, sigma=0.3, seed=0, holdout=holdout_fitness)
# r = {best, fitness, improved, holdout_fitness, overfit_flag}
python mutate_forge.py --selftest
```

- **fitness** and **holdout** are functions `vector -> score` (higher is better). Give a holdout whenever the objective is estimated from data, so the guard can fire.
- **overfit_flag** is True when the best improved the training fitness but did NOT improve the holdout - the signal to stop trusting the result.

## Why the guard is the point

A mutation search with no holdout is a p-hacking machine with extra steps: run it long enough and it will "find" an edge in pure noise. The holdout check is what separates a real improvement from an overfit one. Treat an overfit_flag as a hard stop, and for anything that will be traded, promote the winner through **pre-register** + **forward-score** (an in-sample evolved optimum is a lead, never a result), and give the surviving signal the full null treatment in **signal-nulls**.
