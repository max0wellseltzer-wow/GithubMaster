---
name: shapley-potluck
description: Split a strategy's total result fairly among its components (filters, signals, rules, data sources) with exact Shapley values over every on/off subset (sampled with standard errors beyond 12 components), shown beside the two naive splits that do not add up - SOLO (each alone) and LAST-IN (drop each from the full set) - so the interaction between components becomes visible. Inputs are a CSV of subset runs or a Python evaluator. Use this whenever a strategy or screen has several toggles and Max asks "which part is doing the work?", "how much does the volume filter add?", "who gets credit for the Sharpe?", "can we drop a component?", or an ablation table's numbers do not sum to the total. Paper-only research. Pairs with epistasis-scan (which interactions exist), mda-importance (feature importance in a model), heritability and decorative-check.
---
# shapley-potluck

## The pitch [IMAGINED]
A potluck where the bill is split by what each guest's dish added to every possible table: a dish that only
shines next to another gets half the credit for the pair, a guest who brought nothing pays nothing, and the
shares add up to the whole bill.

## The mechanism [REAL]
Shapley (1953): phi_i = sum over subsets S without i of |S|!(n-|S|-1)!/n! * (v(S+i) - v(S)). It is the only split
that is efficient (sums to v(all) - v(none)), symmetric, gives a do-nothing component 0, and is additive across
games. Selftest: glove game {L, R1, R2} gives L 2/3 and R 1/6 each (the textbook values); a filter pair that only
works together gets 0.5 each, while SOLO credits each 0 and LAST-IN credits each 1 - neither sums to the total.
Closest live skills: epistasis-scan estimates main and interaction EFFECTS from a factorial grid (which toggles
interact, with significance) - it does not hand out shares that sum to the total; mda-importance permutes features
of a fitted model; heritability splits variance, not a result. A Banzhaf-weighted variant (1/2^(n-1)) was planted
as a bug and the textbook test caught it.

## Procedure
1. List the components (n <= 12 for exact; more uses permutation sampling). Run every on/off subset once with the
   same data and costs, record the metric (CSV: one 0/1 column per component + a value column), or write
   `value(frozenset) -> float`.
2. Run the tool. Read Shapley as "credit"; a component with Shapley near 0 is a decorative-check candidate; a big
   gap between SOLO and LAST-IN means it only works with others (look at epistasis-scan).
3. The values are about THIS metric on THIS sample: each subset's metric still needs its own significance
   (2^n subsets is a search: count them in significance-budget).

## The tool
```
python shapley.py runs.csv --value sharpe
component           shapley       solo    last-in
rsi                    +0.5         +0         +1
vol                    +0.5         +0         +1
dummy                    +0         +0         +0
v(all) 1 - v(none) 0 = 1; sum of Shapley 1 (exact); sum solo 0, sum last-in 2
python shapley.py --eval strat.py:value --components a,b,c,...,n --samples 2000 --seed 1
python shapley.py --selftest
```
(the table is the selftest's pure-interaction game).

## Proof (selftest 8/8)
Additive game returns the weights; glove game 2/3, 1/6, 1/6; pure interaction 0.5/0.5 with dummy 0; efficiency;
14 components sampled within 4 SE of the exact answer; CSV of all 8 subsets reproduces the glove game; a missing
subset is refused. Planted 5, caught 5 (Banzhaf weights, last-in from the full set, sampled order sorted, exact
path for 14, missing subset accepted).

## Provenance
- skill-foundry dry run 2026-10-16: `shapley-potluck: PASSES ALL GATES` (metaphor BUILD; finder top hit heritability norm 0.22 vs 0.6; no collision; source-labels 1 REAL 1 IMAGINED).
- OUT THERE extra (game theory / cooking), K_evidence_stats, 2026-10-16.
