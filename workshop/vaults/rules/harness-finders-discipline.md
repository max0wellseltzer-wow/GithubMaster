<!-- copied 2026-11-25 from brain protocols/harnesses/max-rules/finders-discipline.md (origin/main 5d134a0) for ticket 22; the brain copy is the source -->
---
name: Finders Discipline
purpose: max-rules
when: How to build Max's 'find the most profitable X' tools in C:\\Autotrade — as honest sensitivity finders, never bare…
source: C:/Autotrade/claude_components/memory/finders-discipline.md
---
---
name: finders-discipline
description: "How to build Max's 'find the most profitable X' tools in C:\\Autotrade — as honest sensitivity finders, never bare optimizers"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 085faced-8dfd-45cc-835a-204df9b7a37a
  modified: 2026-10-07T12:07:16.268Z
---

When Max asks for code that "finds the greatest single tweak / the most lucrative data point / the highest indicator correlation / several more such finders" (he asked for >=8 on 2026-10-07), build them as SENSITIVITY/ABLATION finders in tv-tests `harness/sensitivity.py`, not as optimizers that adopt the winner. The suite already there: best_parameter_tweak, most_influential_datapoint, best_feature_to_add/drop, best_threshold, cost_fragility, seed_stability, indicator_redundancy, predictive_overlap.

**Why:** searching for the most profitable single change IS the overfitting machine the whole system (blind test, pre-registration, matched null, 0.05/k) defends against — the best of k tries looks good by luck alone.

**How to apply:** every finder returns k (how many single changes it tried) and, where computable, whether the winner beats a matched/shuffled null; the winner is a HYPOTHESIS to pre-register (41d: SELECTION, not a result), never a setting to adopt. Fragility finders (datapoint/cost/seed) invert "lucrative" into "does the result dangerously hinge on this one point/bp-of-cost/seed." As of 2026-10-07 all three honest tests (blind v1 lock 17f039b6, blind v2 lock bdc9f2aa, finder demo on real pc/vd signals) find NO edge on the 720 cached Kraken bars, and the indicator firing flags are near-orthogonal — the code is EXPLORE scaffolding, "very very premature" (Max's words), not a proven edge. D22 stands: no real orders. Related (notes of another project, not in this vault): autotrade-system, slopog-protocols.
