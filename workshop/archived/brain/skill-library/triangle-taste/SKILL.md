---
name: triangle-taste
description: The sensory-science triangle test as a distribution-free "can anything tell these apart?" check - two samples of numbers (returns of variants A and B, latencies, scores) are shuffled into DISJOINT triads, the odd one out is the point farthest from the other two, and correct picks are scored against chance 1/3 with an exact one-sided binomial p and the Thurstonian d' of the triangle method; also takes real judge trials (--trials CORRECT,TOTAL) from a person or an LLM shown three outputs. DISTINGUISHABLE or INDISTINGUISHABLE. Use this whenever Max asks whether two strategy variants, prompts, model outputs or feeds differ in any way (spread, shape or level, not just the mean), whether a judge can really tell A from B, or before calling a change "no effect" on a mean test alone. Paper-only. Pairs with sharpe-diff, model-confidence-set and calibration-check.
---

# triangle-taste

OUT THERE extra (food science and wine tasting).

## The pitch [IMAGINED]

A taster gets three glasses, two of them the same wine, and picks the odd one. Guessing gives 1/3 right. Beating 1/3 by more than luck proves the wines differ in SOME way, without saying how. Variants in this workspace are wines.

## The mechanism [REAL]

Disjoint triads keep trials independent, so the exact binomial is honest. The odd-one-out rule is the largest sum of absolute gaps. d' comes from the triangle psychometric function `pc = 2 * int_0^inf [Phi(-z sqrt3 + d sqrt(2/3)) + Phi(-z sqrt3 - d sqrt(2/3))] phi(z) dz`, inverted by bisection; d'=0 gives pc=1/3, checked to 1e-4. Selftest evidence: two N(0,1) samples of 300 give 200 triads, INDISTINGUISHABLE. The **same mean with triple the spread** is DISTINGUISHABLE. A t-test on means would miss that case, and it is the one that matters when a "no-edge" variant changes risk. The 2026-10-15 merge wave (metaphor-to-algorithm) found most metaphor skills folding into existing tests. This one does not: no live skill counts odd-one-out triads or reports d'.

Closest live skills and why they differ: sharpe-diff and model-confidence-set compare one summary (Sharpe, mean loss). calibration-check scores probabilities. None tests "any difference at all" from triads, and none turns judge trials into p and d'. metaphor.py: BUILD.

## Procedure

1. Put each variant's per-period numbers in a file (one per line, or a CSV column via `--col`).
2. `python triangle_taste.py a.txt b.txt` reports the first partition's p, plus the median proportion correct over 21 seeded partitions (stability).
3. For an LLM-judge or human test: show three outputs (two from one variant) N times, count correct picks, and run `--trials 23,45`.
4. INDISTINGUISHABLE with few triads is weak evidence. 100+ triads is better (see d').

## Tool

```
python triangle_taste.py A.txt B.txt [--col N] [--reps 21] [--seed 1] [--alpha 0.05]
python triangle_taste.py --trials CORRECT,TOTAL
python triangle_taste.py --selftest
```
Output (demo: N(0,1) against N(0,3), 300 each, same mean): `85/200 odd-one-out correct (pc 0.425, chance 0.333); median pc over 21 partitions 0.405`, `p = 0.004236 (exact binomial, one-sided); Thurstonian d' = 1.044; VERDICT DISTINGUISHABLE`. Judge mode `--trials 23,45` gives `p = 0.010302 ... d' = 1.524; VERDICT DISTINGUISHABLE`.

Selftest: 10 checks (d'=0 gives 1/3, d' round trip, monotone, exact binomial tail, binomial tail at n=5000 without overflow, same distribution INDISTINGUISHABLE with 200 triads, spread-only difference DISTINGUISHABLE, mean shift, chance-level judge, column read). **Planted 1, caught 1.** Scoring the wrong cup failed 2 checks. The binomial tail is summed in log space since 2026-10-24: the survey hit `OverflowError` at 2000+ triads when `math.comb(n, i)` was multiplied by a float.

Pairs with sharpe-diff, model-confidence-set, calibration-check and signal-nulls.

## Provenance

`skill-foundry dry run 2026-10-16: triangle-taste: PASSES ALL GATES`. Finder top hit: diff-patch, norm 0.16.
