---
name: stigmergy
description: Rank things by usage with automatic forgetting - each use deposits 'pheromone' that strengthens an item, and a periodic evaporation decays everything, so hot items rise and abandoned ones fade on their own. Use this whenever Max wants a usage-weighted / recency-weighted ranking that forgets, a hot-list of recently-active items, a self-pruning popularity score, or asks to "surface what's being used and let the rest drop" - and to adapt weights/capacity to usage like bone remodels to load (grow where used, shrink where idle, a structure that reshapes itself around actual demand; osteogenesis). Pairs with half-life, vestigial and stigmergy's cousin diffuse-rank.
---

# stigmergy

Ants find good routes with no planner: each lays pheromone on the path it walks, the pheromone evaporates over time, so well-used paths strengthen and abandoned ones vanish. It is a beautiful model for any ranking that should reflect recent usage AND forget on its own - no manual cleanup, no cache eviction policy to tune, just deposit-on-use and evaporate-over-time.

## The tool (ships with this skill)

`stigmergy.py` - pure stdlib, deterministic, selftest 6/6:

```
from stigmergy import deposit, evaporate, rank
deposit(trail, "item-A")          # reinforce on each use (mutates the trail dict)
trail = evaporate(trail, rate=0.5)# decay everything once per tick; sub-floor items are forgotten
rank(trail)                       # [(item, strength), ...] strongest first
python stigmergy.py --selftest
```

- **deposit** accumulates strength on use; **evaporate** decays all trails by `rate` each tick and prunes anything below the floor - that pruning is the automatic forgetting.

## When to use it

A "recently hot" list of files/commands/queries/symbols, a self-pruning popularity ranking, a cache priority that forgets cold entries without an explicit eviction policy, a drifting leaderboard. Tune the deposit amount and evaporation rate to set how fast attention shifts. It is the discrete-event cousin of `half-life` (continuous decay of a single value) and complements `diffuse-rank` (importance from graph structure rather than from usage events).

## Remodel structure to load (merged from osteogenesis)

Wolff's law: bone deposits where stressed and resorbs where idle. Where stigmergy deposits on use and evaporates GLOBALLY to give a decaying RANKING, remodeling is per element - grow-if-loaded / shrink-if-idle - so the STRUCTURE itself converges to the demand map (capacity allocation, adaptive weighting, pruning).

```
from osteogenesis import remodel, remodel_cycles
remodel(weights, load, deposit=0.2, resorb=0.1)      # one cycle
remodel_cycles(weights, load, cycles=100)            # converge to the load shape
python osteogenesis.py --selftest   # 6/6
```
An element with `load > 0` grows by deposit x load (heavier load strengthens faster); an unloaded one shrinks by the `resorb` fraction toward 0. `vestigial` is the one-shot detector of what's gone unused; this is the continuous version that both strengthens and resorbs.
