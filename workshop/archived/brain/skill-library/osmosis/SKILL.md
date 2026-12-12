---
name: osmosis
description: Balance a quantity across compartments until their concentrations equalize, conserving the total exactly - a rate-limited, conservative load/pressure balancer. Use this whenever Max wants to balance load/work/resources across workers or buckets, smooth an uneven distribution toward even, model flow from full to empty, or asks to "even this out" / "spread the load" without creating or losing any of the total - and, with adjacent-cell topology, to smooth/blur a profile by LOCAL nearest-neighbor exchange that ripples at finite speed (local mixing, diffusion, spreading a value to neighbors over time, softening a spike while preserving the total; convection). Pairs with diffuse-rank, fission (split in two) and conserve-check (the total must hold).
---

# osmosis

Across a permeable membrane, solvent flows from the low-concentration side to the high until the two equalize - a system finding balance on its own while conserving everything. As a tool that is a conservative load balancer: given amounts in several compartments, each step moves a bounded fraction of the way toward the shared mean, leveling the distribution without ever creating or destroying any of the total (the inflows and outflows cancel exactly).

## The tool (ships with this skill)

`osmosis.py` - pure stdlib, deterministic, selftest 6/6:

```
from osmosis import equalize
r = equalize([10, 0, 0, 0, 0], rate=0.5)   # -> {final: [2,2,2,2,2], steps, converged, total}
python osmosis.py --selftest
```

- **rate** sets how fast it levels: `1.0` equalizes in a single step; `0 < rate < 1` approaches the mean monotonically (no overshoot). The **total is conserved exactly** at every step.

## When to reach for it

Spreading work evenly across workers/shards, smoothing an uneven allocation toward balance, modeling pressure/flow equalization, or any "even this out while keeping the sum fixed" task. The conservation guarantee is the point - if a balancing step ever changed the total you'd have a leak; pair with `conserve-check` to assert the total holds across a more complex rebalancing, and with `fission` when the goal is a clean two-way split rather than full equalization.

## Adjacent-cell topology (merged from convection)

Same conserving neighbour-averaging rule, but each cell exchanges only with its ADJACENT cells, so a spike reaches the far end only after several steps (finite propagation speed). Pick it when distance should matter (gradual smoothing, blurring, local mixing); pick `equalize` when adjacency doesn't.

```
from convection import step, relax
step(cells, rate=0.2)               # one nearest-neighbour relaxation (conserves the total)
relax(cells, rate=0.2, steps=200)   # repeat to a smooth/flat profile
python convection.py --selftest     # 6/6
```
Reflective boundaries conserve the total exactly; keep `rate` < 0.5 for stability.
