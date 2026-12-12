---
name: epistasis-scan
description: Find which toggles or parameters only work together - from a full or fractional factorial grid of boolean switches / parameter levels with outcomes, estimate every main effect and every pairwise interaction (sum of squares, signed 2x2 effect), get p-values from pure-error F-tests or a residual-permutation null, rank them and Benjamini-Hochberg correct across all pairs, and flag aliased interactions in fractional designs. Use this whenever Max has a grid of feature flags, filters or strategy parameters and asks "do these interact?", "does X only help when Y is on?", "which combos matter?", or wants to know if effects simply add up before tuning one knob at a time (paper-only research). Pairs with fdr-control, heritability, mda-importance, rule-miner and pre-register.
---

# epistasis-scan

Seed: Max's nature-inspired prompt on epistasis, where genes' effects depend on each other. Bateson (1909) named it for a gene masking another. Fisher (1918) gave the statistical sense: the double mutant is not the sum of the two single mutants. On a grid of toggles that is the two-factor interaction of factorial design (Box, Hunter & Hunter, *Statistics for Experimenters*). If two filters interact, tuning them one at a time finds the wrong optimum.

## The tool (ships with this skill)

`epistasis.py`, pure stdlib, imports `fdr-control` (BH) and `heritability` (F tail). Selftest 7/7: in a replicated 2^5 grid the planted t1:t3 interaction ranks first with effect +1.39 (planted +1.20, p 4.5e-14), and the additive grid shows 0/10 interactions after BH.

```
from epistasis import scan, report
rep = scan([({"stop": 0, "filter": 1, "lookback": 20}, outcome), ...], q=0.10)
print(report(rep))     # main effects, pairs ranked by p (* = survives BH), ALIASED flags, EPISTASIS line
rep["discoveries"]     # pairs surviving BH
python epistasis.py --csv grid.csv --y sharpe [--q 0.05]
python epistasis.py --selftest
```

- Interaction SS comes from each pair's table of means, df (a-1)(b-1), so factors can have more than 2 levels. For 2 x 2 pairs it also gives the signed effect (y11 - y10 - y01 + y00)/2.
- p-values: an F-test against pure error when grid cells are replicated. Otherwise a permutation null shuffles the residuals of the additive model, so main effects stay and only the interaction is nulled.
- A pair with a missing level combination or unequal cell counts is rejected with a message naming the pair and the cell. In 2-level fractional designs, an interaction whose column equals another effect's column is accepted but flagged ALIASED, because it cannot be told apart from that effect.

## Uses and limits

BH at q = 0.10 still lets about 1 in 10 discoveries be false. The selftest's planted grid shows one such extra pair, so confirm a discovered interaction on new data before building on it. Only pairwise interactions are scanned. Three-way terms are left in the residual. Permutation p-values are floored at 1/(n_perm+1). The outcomes must be comparable runs, such as the same period and the same costs. If the grid points are themselves the result of a search, run `pbo-overfit` as well. Paper-only research.
