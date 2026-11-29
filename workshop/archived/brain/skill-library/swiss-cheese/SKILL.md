---
name: swiss-cheese
description: Apply James Reason's Swiss-cheese accident model to a set of gates - from a planted-faults x gates catch matrix (CSV or JSONL, blanks for not run) list the ESCAPES no gate catches, each fault's redundancy, the SINGLE-POINT gates that are the only catcher of some fault, REDUNDANT and useless gates, a hole-alignment ratio (escapes observed vs expected if gates missed independently - above 1 means the slices share a blind spot), the gate pairs whose miss sets overlap most and a greedy smallest covering set, with a verdict LEAKY, THIN or LAYERED. Use this whenever several checks, guards, tests or reviewers defend the same pipeline and Max asks "do our layers actually overlap?", "what gets past everything?", "which check can we not lose?", "are these checks redundant?", after a plant sweep or mutation run, and before retiring any gate. Pairs with gate-registry and shapley-tests.
---
# swiss-cheese

## The pitch [IMAGINED]
In Reason's model every defence is a slice of cheese with holes; an accident happens when the holes line up. Adding
slices helps only if their holes are in different places. A workspace with lint, unit tests, a canary, a guard and
a reviewer feels layered - but if every layer misses the same planted fault, it is one slice five times.

## The mechanism [REAL]
A catch matrix (fault x gate) is the slice-and-hole picture. The tool computes the aligned holes (faults no gate
catches), per-fault redundancy, sole catchers, gates dominated by others, the independence baseline (sum over faults
of the product of each run gate's miss rate) against the observed escapes, pairwise Jaccard of miss sets, and a
greedy set cover. Evidence: the 2026-10-16 catalogue judgement asked which gates can fail at all (gate-registry) and
which ever catch (module-rent); neither asks whether the gates catch DIFFERENT things. shapley-tests (closest live
relative, foundry finder top hit was escape-velocity at 0.22) splits credit for killed mutants among tests; it does not
measure hole alignment against independence or name escapes and sole catchers across heterogeneous gates.

## Procedure
1. Build the matrix: plant each fault once (plant-ledger, gate-registry or brood-parasite-check) and record per
   gate caught/missed. Leave a cell blank when that gate was not run on that fault.
2. Run swiss.py. LEAKY -> write a gate for each escape first. THIN -> the SINGLE-POINT gates are load-bearing;
   never retire them (module-rent EVICT does not apply). Alignment well above 1 -> the gates share an assumption;
   the aligned pair shows which.
3. REDUNDANT gates are candidates for a slower cadence, not deletion: redundancy is the point of layers.

## The tool
```
python swiss.py catch_matrix.csv          # the selftest's 6x4 matrix; real output
6 faults x 4 gates
ESCAPES (2): f3, f5
SINGLE-POINT unit: only catcher of f2
REDUNDANT: canary, lint   CATCHES NOTHING: review
escapes observed 2 vs 1.00 if gates missed independently (alignment 2.00)
aligned holes canary + lint: miss-set Jaccard 0.75
aligned holes canary + review: miss-set Jaccard 0.67
aligned holes lint + review: miss-set Jaccard 0.50
greedy cover: lint, unit
VERDICT LEAKY
python swiss.py --selftest
```
Exit 0 only for LAYERED. Cells accept 1/0, y/n, true/false, caught/missed, killed/survived, red/green.

## Proof
Selftest 13/13 on a hand-computed matrix: escapes, the sole catcher, redundant and useless gates, a blank cell kept
out of the miss rate, expected escapes 1.0 and alignment 2.0 by hand, a 2-gate cover, LEAKY / LAYERED / THIN
verdicts, JSONL input, a non-catch cell refused.
Planted 5, caught 5 (escapes counted as single points, any-instead-of-all for redundancy, unrun gates multiplied in,
blank cells counted as misses, THIN verdict removed).

## Pairs with
gate-registry, module-rent, shapley-tests, plant-ledger, mark-recapture (how many faults no finder caught),
brood-parasite-check.

## Provenance
- skill-foundry dry run 2026-10-16: `swiss-cheese: PASSES ALL GATES` (finder top hit escape-velocity norm 0.22 vs 0.6; metaphor BUILD; no collision).
- OUT THERE extra (aviation and hospital safety science), built for the N2 gates group.
