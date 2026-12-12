---
name: conservation-law-audit
description: Check numerically whether a claimed conserved quantity is conserved along a simulated or computed trajectory. Use this whenever a text claims invariance of energy, momentum or another quantity.
---

# conservation-law-audit

1. Write the quantity as an explicit function of the state.
2. Integrate the equations of motion and record the quantity over time.
3. Print the maximum drift relative to its initial value.
4. Compare the drift with the integrator's order; report conserved only if the drift shrinks with step size.

Parents: theoretical-physicist (Noether's theorem and conservation laws) x computational-physicist (energy drift in integrators) x VERIFY cheapest falsifier first

Status: Method only: not yet tested on this project.
