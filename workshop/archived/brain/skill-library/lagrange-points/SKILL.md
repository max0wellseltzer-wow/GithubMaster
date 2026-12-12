---
name: lagrange-points
description: Find the equilibria of a small dynamical system dx/dt = f(x) (1-3 dimensions, f given as a Python function) and classify their stability, the way Lagrange points are found and judged - seeded multi-start Newton with a numeric Jacobian, deduplicated; 1-D derivative sign, 2-D trace/determinant test, 3-D closed-form characteristic cubic (stable or unstable node/spiral, saddle, saddle-focus); plus rough basins of attraction from forward RK4 integration. Use this whenever Max has a feedback model (sandpile, homeostasis, inventory, a two-strategy crowding loop, an adoption curve) and asks where it settles, whether a resting point is stable, how many steady states there are, or which starting states end where. Pairs with sandpile, homeostasis, hysteresis and logistic-growth.
---

# lagrange-points

Method: **Lagrange points and linear stability analysis.** Lagrange (1772) found the five points where a small body co-rotating with two large masses feels no net force. L1 to L3 are saddles: a nudge grows, so spacecraft parked there need station-keeping. L4 and L5 are stable when the mass ratio exceeds about 25 (Routh's criterion, from memory - verify), which is why Trojan asteroids gather there. The method generalises to any flow. First find where f(x) = 0. Then linearise, using the Jacobian J at that point, whose eigenvalues decide the fate of a small push:

- **1-D**: f′(x) < 0 is stable, > 0 is unstable.
- **2-D**: trace/determinant. det < 0 is a saddle. det > 0 with tr < 0 is stable and with tr > 0 is unstable. tr² < 4·det means a spiral, otherwise a node (from memory - verify).
- **3-D**: the characteristic cubic λ³ − tr·λ² + m₂·λ − det = 0 (m₂ = sum of the principal 2×2 minors). Its roots come in closed form: one real root by bisection, then deflation to a quadratic. All real parts < 0 is stable, all > 0 is unstable, mixed is a saddle (a "saddle-focus" if complex). No library eigen solver is needed.

## The tool (ships with this skill)

`lagrange.py`, pure stdlib, selftest 7/7 in ~2 s:

```
from lagrange import analyse, report, classify, jacobian
res = analyse(lambda x: [x[1], -math.sin(x[0]) - 0.5 * x[1]], bounds=[(-4, 4), (-2, 2)])
print(report(res))   # each equilibrium: location, kind, eigenvalues, how many basin starts settled there
python lagrange.py --selftest
```

- Equilibria come from 60 seeded starts of damped Newton (central-difference Jacobian, backtracking), kept only inside `bounds` and deduplicated.
- Basins come from 40 seeded starts integrated forward with RK4 (dt 0.05, 800 steps). Each start is credited to the equilibrium it ends within 1e-3 of, or marked "unsettled" (a cycle, chaos, escape or slow convergence).
- Selftest: the logistic map gives 0 unstable and 1 stable. The bistable x − x³ gives ±1 stable with every basin start landing on one. The damped pendulum gives the origin as a stable spiral and ±π as saddles. Lorenz at ρ = 28 gives exactly 3 equilibria (the origin a saddle, C± saddle-foci). diag(−1, −2, −3) yields exact eigenvalues. Planted bad input: x′ = 1 + x² returns no equilibria rather than a fake root, and a wrong-dimension f raises.

## Uses and limits

- Use it on daisyworld- or homeostasis-style models: where does the regulated variable rest, and does the rest survive a nudge? Count the stable equilibria: two means bistability, so expect hysteresis.
- Linear stability is local. "Stable" means small pushes die out, not that every start ends there (that is what the basin counts are for). Degenerate cases (zero real part) need nonlinear analysis, and the tool says "degenerate" rather than guess.
- Multi-start Newton can miss an equilibrium whose Newton basin is tiny. Raise `starts` or widen `bounds`, and don't treat "not found" as "doesn't exist".
- Basins are rough (40 starts, finite time). A chaotic or slowly converging system shows as "unsettled", and that is the honest label.
