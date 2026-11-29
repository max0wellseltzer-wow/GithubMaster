---
name: broadcast-spawn
description: Generate many candidates at once and keep only the ones that pass a fertilization gate, reporting the survival rate - quantity plus a brutal filter, where a low rate is information (strict gate or poor candidates) rather than a failure. Use this whenever Max wants to try many options and keep the few that work, fan out a search, mass-generate then filter, screen a big candidate set against a criterion, or asks to "throw a lot at the wall and see what sticks (properly)" - and to produce distinct still-valid variants of ONE seed (test fixtures, config variants, jittered inputs, "a bunch of valid variations of this"; parthenogenesis). The fitness front-end to cross-breed's population soup; a reproduction-family skill (coral broadcast spawning); pairs with signal-nulls, self-attacking-referee and mutation-forge.
---

# broadcast-spawn

Coral releases millions of gametes into the current and only the few that fertilize become offspring - the strategy is overwhelming quantity through a brutal filter. It is the right shape whenever selection is cheap and generation is cheap: make many candidates, pass each through a gate, keep the viable ones, and - importantly - report the fertilization RATE, because the rate is diagnostic. A very low rate means your gate is strict or your candidates are poor; a very high rate means your gate isn't really filtering.

## The tool (ships with this skill)

`broadcast_spawn.py` - pure stdlib, deterministic, selftest 6/6:

```
from broadcast_spawn import broadcast, spawn
broadcast(candidates, fertilize)                    # filter a population you already have
spawn(gen_fn, fertilize, n=1000, seed=0)            # generate n via gen_fn(rng), then filter
# -> {viable, spawned, fertilized, rate}
python broadcast_spawn.py --selftest
```

## Watch the rate, and guard against selection luck

The rate is the signal to read: if you broadcast 1000 candidates against a noise-level gate, roughly `rate x 1000` will pass by luck alone - so a broadcast-spawn that selects "winners" from pure noise is exactly a multiple-comparisons trap. When the gate is a statistical test, deflate for the number spawned (that is what `signal-nulls`' multiplicity bar and `self-attacking-referee`'s null tournament are for) before believing any survivor. This is the fitness front-end to `cross-breed`'s population soup: soup breeds the population, broadcast-spawn is the gate that culls it down to what's worth building.

## Single-parent variants (merged from partheno)

Diverse children of ONE good seed, each independently VIABLE by the parent's own standard. Unlike mutation-forge (hill-climbs toward a better child) it only wants children that still WORK, and never forces a birth.

```
from partheno import reproduce
r = reproduce(seed, vary=lambda p, rng: ..., accept=lambda c: ..., n=200, seed=1, want=10)
# r = {variants, tried, viable}
python partheno.py --selftest   # 6/6
```

`vary(parent, rng)` mutates the seed; `accept(child)` is the viability standard; children equal to the parent or an already-kept child are skipped; stops at `want` viable or after `n` tries. A `viable: 0` result is a real signal that `vary` never lands in the region `accept` allows.
