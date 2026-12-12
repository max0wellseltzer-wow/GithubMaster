---
name: rising-sequences
description: Audit a shuffle or permutation routine - the engine inside permutation nulls, random-entry baselines and label-shuffle tests - against a uniform shuffle on four exact facts - position uniformity (chi-square), Bayer-Diaconis rising sequences, original neighbours still adjacent, and fixed points - and report UNIFORM or UNDER-MIXED naming the structure the routine preserves. Use this whenever a null test uses its own shuffle, rotation, block shuffle or resampler, when a hand-written swap loop appears in a null, when a p-value from a permutation test looks too good or too bad, or Max asks "is this shuffle actually random?", "what does this null keep?", "how many shuffles are enough?". Paper-only research. Pairs with self-attacking-referee, null-calibration-certificate, signal-nulls and bootstrap-ci.
---
# rising-sequences

## The pitch [IMAGINED]
Card magicians and Bayer & Diaconis (1992) know a deck is not mixed until about seven riffle shuffles, because
each riffle at most doubles the deck's "rising sequences" and a trick can read the ones that survive. A permutation
null is a deck: if its shuffler leaves rising sequences, neighbours or fixed points behind, the null keeps
structure the test assumed it destroyed.

## The mechanism [REAL]
For a uniform permutation of n: each value lands in each position with probability 1/n; rising sequences have
mean (n+1)/2 and variance (n+1)/12; successions (v directly followed by v+1) have mean (n-1)/n and an exact
variance from pair indicators; fixed points have mean 1 and variance 1. The selftest checks every moment against
full enumeration of the 120 permutations of 5. The routine is run R times; each statistic's mean gets a z-test,
the position table a chi-square; Bonferroni over the four.
Selftest outcomes: random.shuffle UNIFORM; the classic swap-with-any-index loop caught on position (and the rest);
one Gilbert-Shannon-Reeds riffle caught on rising sequences; a circular rotation null keeps neighbours
(adjacent, rising); a shuffle that does nothing 5% of the time leaves fixed points.
Closest live skill: self-attacking-referee (null_audit_sweep.py audits whether a NULL's false-alarm rate is right on
clustered worlds) - it judges the test's output; this judges the shuffler underneath, without any data.
null-calibration-certificate certifies a p-value method; markov-chain fits transition matrices.

## Procedure
1. Expose the routine as `shuffle(xs, rng)` returning the new list (or shuffling in place).
2. Run with n near the real block count (8 is a good default; small n shows bias best) and a few thousand reps.
3. UNDER-MIXED on a routine meant to be uniform -> fix it (use random.shuffle). On a routine meant to keep
   structure (rotation, block bootstrap) -> the named tests are exactly what it keeps: write that beside the null.

## The tool
```
python riffle.py my_null.py:shuffle --n 8 --reps 6000
audit of 6000 shuffles of 0..7
  position  chi2 ... df 49                p ...
  rising    mean ... vs 4.500             p ...   <- PRESERVED STRUCTURE
  adjacent  mean ... vs 0.875             p ...   <- PRESERVED STRUCTURE
  fixed     mean ... vs 1.000             p ...
VERDICT: UNDER-MIXED (rising, adjacent)
python riffle.py --selftest
```
(shape of the rotation-null case). Exit 0 UNIFORM, 3 UNDER-MIXED.

## Proof (selftest 9/9)
Rising sequences by hand (incl. [1,3,0,2] -> 3, which needs positions, not descents); succession and rising-sequence
moments equal enumeration; the five shufflers above classified as stated; a routine dropping an element refused.
Planted 5, caught 5 (rising counted as descents, succession variance as independent, position test dropped,
permutation check removed, fixed-point variance inflated).

## Provenance
- skill-foundry dry run 2026-10-16: `rising-sequences: PASSES ALL GATES` (metaphor BUILD; finder top hit markov-chain norm 0.19 vs 0.6; no collision; source-labels 1 REAL 1 IMAGINED).
- OUT THERE extra (card magic / combinatorics), K_evidence_stats, 2026-10-16.
