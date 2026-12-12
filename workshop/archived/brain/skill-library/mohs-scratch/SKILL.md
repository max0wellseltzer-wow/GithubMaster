---
name: mohs-scratch
description: Order a test suite by hardness the way the Mohs scale orders minerals - from a test x mutant (planted bug) kill matrix, test A scratches test B when A kills every mutant B kills; report DEAD tests (kill nothing in this mutant set), TWINS (identical kill sets), SUBSUMED tests with the harder test that covers them, the MAXIMAL tests (checked to cover every kill), the Hasse cover edges and the longest hardness chain. Use this whenever Max asks which tests are redundant, which assertions a plant set never exercises, which test is strictly stronger than another, before trimming a slow suite, or after plant-ledger, mutation-audit or kill_matrix runs produce per-test kills.
---
# mohs-scratch

## The problem
[IMAGINED] Mohs ranked minerals with one rule - whatever scratches another is harder - and got a usable scale without
measuring hardness directly. [REAL] Kill matrices exist in this workspace (plant-ledger, mutation-audit, shapley-tests,
swiss-cheese read them) but nothing asks the partial-order question: is this test strictly weaker than that one?
shapley-tests splits credit, swiss-cheese finds escapes; neither says "test B is scratched by test A, so B adds no
catch A lacks". First run (2026-10-16) on gradable-acceptance's own selftest (14 assertions x 8 planted bugs, built
with `_work/kill_matrix.py`): 6 assertions killed none of the 8 plants (the plant set never exercises them - a gap in
the plants, not proof the assertions are useless), no assertion is subsumed by another, and the 8 maximal assertions
each catch their own plant - the suite is wide, not deep (ladder length 1).

## Procedure
1. Build the kill matrix: rows = mutants, columns = tests (1 = killed). `_work/kill_matrix.py TOOL SPEC OUT.csv` makes
   one from a plant spec and a selftest's PASS/FAIL lines.
2. Run the tool. DEAD under one plant set = write plants that exercise those tests, not "delete them".
3. SUBSUMED / TWINS are candidates to drop only when the harder test is not slower or flakier; check timing first.
4. A long ladder means layered tests; a ladder of 1 means each test guards its own corner.

## Tool
```
python mohs_scratch.py _work\kills_gradable.csv
  14 tests, 8 mutants killed by at least one
  DEAD      a missing FAILS IF field is MISSING
  MAXIMAL   ...  (cover every kill)
  LADDER    a fully gradable card has no problems
python mohs_scratch.py kills.jsonl --json
python mohs_scratch.py --selftest     # 10 PASS lines
```
Exit 0 report printed, 2 bad arguments.

## Proof
Selftest 10/10. Planted 5, caught 5 (`_work/p_mohs.json`: superset direction, transitive edges, twins, longest chain,
blank cells). A sixth plant (`a < b` written as `a <= b and b != a or a < b`) is an equivalent mutant on distinct
sets and was removed from the count.

## Provenance
skill-foundry dry run 2026-10-16: `mohs-scratch: PASSES ALL GATES (dry run - nothing created)` (top finder hit
shapley-tests norm 0.19). metaphor-to-algorithm: `BUILD (no skill covers >= 50% of the algorithm query)`; closest
shapley-tests (coverage 0.22) - credit shares and a greedy cover, not the subsumption partial order. OUT THERE extra:
pitch [IMAGINED], mechanism and run [REAL].

Pairs with shapley-tests, swiss-cheese, plant-ledger, mutation-audit and minimal-genome.
