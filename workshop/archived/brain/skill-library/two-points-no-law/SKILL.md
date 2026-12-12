---
name: two-points-no-law
description: Refuses to call a pattern across two periods or two assets a law. Use this whenever a strategy report generalises from two years, two markets or two regimes.
---

# two-points-no-law

1. Count the independent periods or assets behind the claim.
2. Compute a block bootstrap interval for the statistic with the bootstrap-ci skill.
3. Compute the points needed for the stated effect with statistical-power.
4. Write the claim as an observation of n points unless n meets that need.

Parents: bootstrap-ci (interval on small samples) x statistical-power (how many points are needed) x GRADES

Status: Method only: not yet tested on this project.
