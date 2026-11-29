---
name: mutation-overfit-guard
description: Adds an overfitting guard to evolutionary strategy search. Use this whenever parameters are evolved on the same data used to judge them.
---

# mutation-overfit-guard

1. Hold out the final period from the search.
2. Evolve on the earlier part.
3. Score the final survivor on the held-out period.
4. Report the in-sample and held-out gap and number of generations.

Parents: mutation-forge (mutate and select) x anneal (accept worse moves) x HONESTY

Status: Method only: not yet tested on this project.
