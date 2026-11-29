---
name: seed-ablation
description: Removes the seed's sentences one at a time and keeps those whose removal changes behavior on the tasks. Use this whenever a seed is at its size limit and something must go.
---

# seed-ablation

1. List the seed's sentences with numbers.
2. Remove one, run the task set, and score it against the full edition.
3. Mark a sentence DEAD only if removal changed nothing in two separate runs.
4. Finally try the DEAD set removed together, as the singles may not be safe jointly.

Parents: ablation-ladder (remove one rung, keep if goal holds) x apoptosis (remove only after repeated failure) x LOADOUT

Status: Method only: not yet tested on this project.
