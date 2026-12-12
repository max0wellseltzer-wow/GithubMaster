---
name: fugue-verifier
description: Run two independent checks of one claim side by side (two commands, or a saved output and a command) that print key = value numbers, compare every common key within tolerance, and report CONSONANT, or DISSONANT with the first point of disagreement (for a series, the first index where they part), plus an independence check that flags SHARED-CODE when both voices run the same script, identical bytes or the same local helper module. The disagreement is the finding. Use this whenever a number matters enough to compute twice, when a fast path is checked against a slow path, a vendor count against a recount, a gate's p against a re-test, or Max asks "check it a second way", "do the two routes agree?", "are these checks really independent?". Pairs with second-source (two data feeds), reproduce-before-rejudge (saved vs rerun), doubt-mind and fast-path-proof.
---
# fugue-verifier

Pairs with second-source (two independent DATA sources) and reproduce-before-rejudge (one method, saved vs now):
fugue is two independent METHODS on one claim, run live, with the independence itself checked.

## The problem (2026-10-13 catalogue #99, used 2026-10-16)
`CROSS_POLLINATION_SKILLS_2026-10-13.md` #99 (graded KEEP): "two independent checks run as voices that must stay
consonant - a dissonance (disagreement) is the finding". The workspace already does this by hand:
`experiments/name_false_passes.py` compares the gate's p with the namer's own re-test ("agree within one null
draw") - philosophy 9, "two routes for what matters" - but each such comparison is bespoke code, and nothing checks
that the two routes do not quietly share the code that would make them agree for the wrong reason.

## Procedure
1. Write the claim as numbers both voices print with the same key names (`total = ...`, `x[3] = ...`).
2. Make the voices independent: different code paths, ideally different authors or libraries. Run fugue; if it
   prints SHARED-CODE, an agreement proves less - fix the voices or say so.
3. Set the tolerance from the claim (exact for counts; one null draw, 1e-3, for Monte Carlo p-values).
4. CONSONANT -> report both values. DISSONANT -> the first dissonance is where to dig (doubt-mind: narrow one
   variable at a time from there). NO-COMMON-KEYS is never agreement.

## The tool
```
python fugue.py --a "python sum_loop.py" --b "python sum_buggy.py" --cwd DIR
  total                        A 31               B 28               DISAGREE
  n                            A 8                B 8                agree
VERDICT: DISSONANT - first dissonance at total: A 31 vs B 28
INDEPENDENCE: no shared script or local module found
python fugue.py --a @saved_gate_output.txt --b "python retest.py" --tol 1e-3
python fugue.py --selftest
```
(the first run is the selftest's). Exit 0 CONSONANT, 3 DISSONANT, 4 NO-COMMON-KEYS or a voice failed.

## Proof (selftest 10/10)
Parsing (both separators, series keys, CRLF, non-numbers skipped); first diverging index x[1]; relative tolerance;
no common keys is not agreement; two independent sums agree; a sum that drops the first row is DISSONANT at
`total`; same script twice and a shared local helper are SHARED-CODE; CLI exit 3.
Planted 5, caught 5 (last instead of first dissonance, helper-import check off, empty compare = CONSONANT,
rtol not scaled, same-file check off).

## Limits
Independence is checked only through files on the command line and their local imports; shared libraries
(numpy, a project package on sys.path) are not seen - name them in the report.

## Provenance
- skill-foundry dry run 2026-10-16: `fugue-verifier: PASSES ALL GATES` (finder top hit reproduce-before-rejudge norm 0.26 vs 0.6; metaphor BUILD; no collision).
- Concrete use: replace the bespoke gate-p vs namer-p agreement count in experiments/name_false_passes.py with two voices and --tol 1e-3.
