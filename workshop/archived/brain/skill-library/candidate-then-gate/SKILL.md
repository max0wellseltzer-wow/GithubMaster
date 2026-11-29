---
name: candidate-then-gate
description: Match or link records across noisy sources (same event on two venues, same entity in two datasets, fuzzy join, dedup) by SEPARATING recall from precision - a high-recall candidate generator proposes, a precision gate parses the hard criteria and rejects look-alikes, and the output is REVIEW_REQUIRED, never an automatic action. Use whenever Max says match, resolve, same event, cross-venue, dedup, entity resolution, or arb, and whenever a wrong match would be costly. Part of the honest-research series; pairs with forward-score and doubt-mind.
---

# candidate-then-gate

A similarity score finds things that LOOK alike. The expensive mistakes are things that look alike but resolve differently. So never let the matcher act - split the job into recall, then precision, then a human.

## The three stages

1. **Candidate generator (recall).** A cheap text/similarity matcher (TF-IDF + rules). Tune it for RECALL - accept false positives on purpose. Its output is a CANDIDATE flagged `REVIEW_REQUIRED`, never a decision.
2. **Precision gate.** Parse the HARD criteria a text matcher cannot see, and reject look-alikes. For events that is: date, threshold + direction, denomination/currency, office/scope, and action class - filing vs event (IPO vs S-1), chamber (House vs Senate), currency (USD vs AUD), outcome type (win vs margin). The gate turns each lead into `CONFIRMED_REVIEW` or `REJECTED_BY_CRITERIA` with reasons.
3. **Human / LLM adjudication before any irreversible act.** The gate raises precision; it does not remove the human. Criteria hidden in a resolution-source body (not the title) still need a reader.

## Why two stages, not one threshold

Precision of a pure similarity matcher PEAKS mid-threshold and COLLAPSES at the top: the most-similar pairs are exactly the dangerous look-alikes (two "Anthropic IPO" markets that resolve on different events). More similarity is not more correctness - which is why a separate criteria gate, not a higher cutoff, is the fix.

## Measure both stages

Report precision AND recall for generator-alone vs generator+gate on hand labels. A good gate lifts precision with little or no recall loss.

## Code in this workspace

`experiments/entity_resolver.py` (generator: `match(poly, mani, threshold) -> (pairs, backend)`), `experiments/resolution_criteria.py` (gate: `parse_criteria` / `criteria_match` / `confirm`), wired in `experiments/nerve_center.py` `cross_venue_candidates()`.

## Proof it works (this workspace, 2026-10-13)

On 29 hand-labeled cross-venue pairs: resolver alone = precision 0.50 / recall 0.667; resolver + criteria gate = precision 1.00 / recall 0.667 (zero recall loss). It CONFIRMED the true "Democrats win 2028" pair and REJECTED the "Anthropic IPO" vs "Anthropic S-1" look-alike. Output stayed `REVIEW_REQUIRED` - never auto-traded (D22).

## The tool (ships with this skill)

```
from gate_eval import evaluate
evaluate(true_pairs, candidates, confirmed)   # precision/recall/F1 for generator vs generator+gate
python gate_eval.py --selftest                # 6/6
```
`gate_eval.py` scores a generator alone vs generator + gate on hand labels and flags any true pair the gate wrongly rejected (recall lost) - the number that tells you whether a gate is earning its keep.
