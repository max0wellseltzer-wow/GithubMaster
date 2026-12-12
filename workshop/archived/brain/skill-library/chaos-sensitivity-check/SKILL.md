---
name: chaos-sensitivity-check
description: Check whether a trajectory result depends on initial conditions or on precision in a chaotic system. Use this whenever a long simulation of a nonlinear system is quoted.
---

# chaos-sensitivity-check

1. Run the trajectory from the initial state and from a state perturbed by 1e-12.
2. Plot the separation and estimate the growth rate.
3. Find the time beyond which the two runs disagree.
4. Report statements about the trajectory as valid only before that time, and about statistics only if they agree.

Parents: nonlinear-dynamics-chaos-scientist (Lyapunov exponents and sensitivity) x dynamical-systems-theorist (invariant sets) x S3 push to the break

Status: Method only: not yet tested on this project.
