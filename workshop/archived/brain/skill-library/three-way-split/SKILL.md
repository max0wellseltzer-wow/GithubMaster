---
name: three-way-split
description: Split exam cases into train, validation and test, so a prompt optimizer's search doesn't grade itself. Use before any automatic prompt or parameter optimization.
---

# three-way-split

1. Train: examples the optimizer may show the model.
2. Validation: the search's score.
3. Test: one look at the end. Anything looked at twice becomes validation.

Parents: MIPRO x Colosseum dev and holdout. Source: https://docs.ragas.io/en/stable/howtos/customizations/optimizers/

Status: Method only: not yet tested on this project.
