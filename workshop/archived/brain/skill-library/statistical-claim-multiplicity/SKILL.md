---
name: statistical-claim-multiplicity
description: Count how many tests, windows or parameters a corpus statistic was chosen from. Use this whenever a statistical significance is quoted for a mathematical pattern.
---

# statistical-claim-multiplicity

1. List every test or window tried, including those not reported.
2. Compute p-values for all, and apply Benjamini-Hochberg with the fdr-control skill.
3. Sweep the window size and see where the conclusion flips.
4. Report the corrected result and the number of trials behind it.

Parents: fdr-control (BH and BY correction) x aperture-sweep (conclusions that flip with the window) x S5 and HONESTY

Status: Method only: not yet tested on this project.
