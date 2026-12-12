---
name: fdr-control
description: Correct for testing many signals, features, tickers or parameter sets at once - Benjamini-Hochberg and Benjamini-Yekutieli false discovery rate control, Storey q-values with an estimate of the share of true nulls, and Bonferroni/Holm family-wise control for contrast - so a list of "significant" results doesn't fill up with luck. Use this whenever Max screens many signals or a whole universe for an effect, runs a test per ticker/feature/bucket/parameter, gets a list of p-values, asks "which of these are real?", or reports how many of N tests came out significant (paper-only research). Pairs with signal-nulls, deflated-sharpe, pbo-overfit, seasonality-test, mda-importance and candidate-then-gate.
---

# fdr-control

Test 1,000 things at p < 0.05 and about 50 will "work" by luck. Bonferroni stops that but is so strict it also kills most real effects: in the selftest it found 18% of the real signals. False discovery rate control asks a more useful question: "what share of my discoveries are false?". Benjamini-Hochberg kept that share at 8.4% (target 10%) while finding 72% of the real signals.

## The tool (ships with this skill)

`fdr.py` - pure stdlib, selftest 8/8:

```
from fdr import bonferroni, holm, benjamini_hochberg, benjamini_yekutieli, storey_qvalues
benjamini_hochberg(pvals, q=0.10)     # list of bools, same order as pvals
benjamini_yekutieli(pvals, q=0.10)    # valid under any dependence between tests (more conservative)
storey_qvalues(pvals)                 # {qvalues, pi0}; discovery when q-value <= your FDR level
python fdr.py --selftest
# 900 nulls + 100 real: BH FDR 0.084, power BH 0.72 / Storey 0.73 / Holm 0.18 / Bonferroni 0.18; pi0 0.904
```

- Use BH for independent or positively correlated tests (most signal screens). Use BY when tests may be negatively dependent or you aren't sure.
- Use Holm or Bonferroni when even one false positive is costly, such as the final go/no-go on a single promoted strategy.

## Uses and limits

Feed it EVERY p-value you computed, including the ones you were going to ignore. Dropping the dull ones breaks the correction. It controls the expected share of false discoveries, not whether any particular discovery is real, so a 10% FDR list of 20 signals still holds about 2 duds. Promote through `forward-score` / `sprt-sequential`. The p-values must be valid to begin with: overlapping returns need `hac-regression` and look-ahead needs `walk-forward-split`. Paper-only.
