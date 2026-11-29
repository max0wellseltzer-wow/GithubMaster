---
name: double-overfit-gate
description: Report DSR and PBO together, since one checks size against luck and the other checks rank stability without distribution assumptions. Use on a search's final candidate.
---

# double-overfit-gate

1. Compute `dsr-after-trials` from the honest trial count.
2. Compute `backtest-pbo` from all trials' returns. Losing the returns of old trials means this can't run: keep them.
3. Passing both is stronger than either, and neither replaces one look at unseen data.

Parents: DSR x PBO. Source: https://www.luxalgo.com/library/concept/probability-of-backtest-overfitting/

Status: Method only: not yet tested on this project.
