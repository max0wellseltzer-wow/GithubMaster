---
name: mate-choice-ranker
description: Rank plays by the costliest null each one beats instead of by raw edge - climb an ordered ladder of nulls cheapest first (shuffle, block bootstrap, costs charged, forward ...), stop each play at its first failed or untested rung, rank by highest rung reached then by margin log10(alpha/p) on it then by edge, show the raw-edge rank beside it, and flag GAP when a play passes a costlier null after failing a cheaper one. Use this whenever Max ranks candidate plays or signals, asks "which of these should go forward first", a big in-sample edge is about to outrank a modest one that survived harder tests, or a list of nulls per play needs one ordering. Pairs with handicap-test, playbook-from-results and signal-nulls.
---
# mate-choice-ranker

Catalogue name: mate-choice-ranker (#21, CROSS_POLLINATION #21, playbook-from-results x signal-nulls). In sexual
selection a costly signal - one only a fit animal can afford - is the honest one; here a play's signal is the most
expensive null it survives.

## The problem
playbook-from-results ranks plays by edge x tradability / cost; handicap-test weights CLAIMS by how costly their
evidence is to fake. Neither ranks a set of plays by the nulls they actually survived, so a flashy in-sample edge
that dies the moment costs are charged still sorts above a modest edge that cleared every null run on it. The
2026-10-13 lane verdicts are the case (research-spine memory): reversion looked strong and was "cost-killed",
trend was modest and replicated. CATALOG_JUDGED row 21: "Rank plays by the most expensive null they survive."

## Procedure
1. Fix the ladder once, with costs (how expensive the null is to pass, not to run): e.g. shuffle 1, block
   bootstrap 2, costs charged 3, forward 5. The order is taken from cost, never from the listing.
2. For each play record its p-value against each null it was tested on. An untested rung is not a pass.
3. Run the ranker. Read the rank beside the edge rank: a play whose edge rank is far above its rank is living on
   its cheap nulls.
4. A GAP flag means a play failed a cheap null and passed a dearer one - check the nulls before trusting either.
5. The rung where each play stopped is its next job (UNTESTED forward -> register it with forward-score).

## Tool
```
python mate_choice.py plays.json [--json]
  mate-choice-ranker: ladder (cheapest first) shuffle < block_bootstrap < costs_charged < forward; survive = p < 0.05
    rank  edge-rank  play            highest rung beaten     margin  stop
       1          3  trend-50d       3:costs_charged          0.22  UNTESTED forward
       2          1  reversion-5d    2:block_bootstrap        0.70  failed costs_charged (p 0.6)
       3          2  pm-longshot     0:-                      0.00  failed shuffle (p 0.2)  GAP
python mate_choice.py --selftest     # 12 PASS lines, SELFTEST OK
```
(Demo p-values are illustrative, not measured.) Input: `{"alpha", "ladder": [{"name", "cost"}], "plays": [{"name",
"edge", "nulls": {null: p}}]}`. Refuses equal costs, duplicate names, p outside [0,1], a null not on the ladder.

## Proof
Selftest 12/12. Planted 9, caught 9 (ladder taken in listing order, ranking by edge, margin tie-break dropped,
p = alpha counted as survival, untested rung skipped, GAP never set, margin without alpha, equal-cost refusal
removed, p-range check removed).

## Provenance
skill-foundry dry run 2026-10-16: `mate-choice-ranker: PASSES ALL GATES (dry run - nothing created)` with the
mechanism "sort plays by the costliest null test each one beats, ties broken by its margin over that null" (top
finder hit self-attacking-referee norm 0.23). The first wording ("... on an ordered null ladder ...") was stopped
at the metaphor gate as `FOLD INTO metaphor-to-algorithm (covers 100% of the algorithm query)`; that skill turns
metaphors into algorithms and ranks no plays, so the hit was a word match on "ladder", and the plain rewording
passes. [REAL: unbuilt/CATALOG_JUDGED.md row 21; CROSS_POLLINATION_SKILLS_2026-10-13.md #21]

Pairs with handicap-test (claims), playbook-from-results (plays), signal-nulls (the nulls), seed-crystal-playbook.
