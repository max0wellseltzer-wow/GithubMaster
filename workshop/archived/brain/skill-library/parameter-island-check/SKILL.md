---
name: parameter-island-check
description: Checks that a good parameter set sits in a plateau rather than a spike. Use this whenever one parameter value is called best.
---

# parameter-island-check

1. Run a grid around the chosen values.
2. Record the metric on each cell.
3. Measure how far each parameter can move before the metric halves.
4. Call a spike if one step collapses it.

Parents: epistasis-scan (interacting parameters) x tolerance-edge (find where it flips) x P3

Status: Method only: not yet tested on this project.
