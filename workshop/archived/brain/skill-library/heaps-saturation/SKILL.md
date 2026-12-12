---
name: heaps-saturation
description: Tell whether a stream of findings is still producing NEW kinds - failure signatures, bug classes, rejection reasons, data-break causes, error codes - from the items in the order found, with an order-free rarefaction curve, a Heaps-law fit V(n) = K n^beta, the Good-Turing chance that the next item is a new kind (singletons / N), the expected new kinds in the next M items and a Chao1 estimate of how many kinds exist; SATURATED or STILL-DISCOVERING. Use this whenever Max asks "are we still finding new problems?", "is this audit done?", "how many kinds of failure are left?", "is another mining pass worth it?", after a red team, a deep mine, a plant sweep or a long debug session, and before declaring a search exhausted. Pairs with novelty-meter (text similarity of generated ideas), logistic-growth, convergence-detector and triage.
---
# heaps-saturation

## The pitch [IMAGINED]
Linguists know a text is still introducing new words when its vocabulary keeps growing as a power of its length
(Heaps' law); ecologists count species the same way and estimate the ones not yet caught from how many were seen
only once. A bug hunt, a red team or a mining pass is a text of findings: its "vocabulary" curve says whether
another pass will find a new kind or only more of the same.

## The mechanism [REAL]
- Rarefaction E[V(n)] = sum over kinds of 1 - C(N - c_k, n) / C(N, n) (exact; independent of arrival order -
  selftest checks a shuffled stream gives the identical fit).
- Heaps fit by least squares on log-log points of that curve; beta 1.000 when every item is new (selftest).
- Good-Turing (1953): P(next is new) ~ f1/N; Chao1 (1984): S + f1^2/(2 f2) - recovers 8 kinds from 400 draws of 8.
- SATURATED needs BOTH Good-Turing < 0.02 and Heaps' next-M forecast < 1: a stream where every kind shows up
  exactly twice has no singletons but is still growing (forecast 30.7 new in the next 50) and stays STILL-DISCOVERING.
Closest live skill: novelty-meter (max text similarity of each generated candidate to earlier ones, rolling
near-duplicate share -> EXHAUSTED). It needs names and descriptions and judges similarity; this counts exact kinds
and estimates the unseen remainder. A mark-recapture idea (two finders' overlap) was refused by the foundry gate
(FOLD INTO interval-merge), so this skill uses the single-stream estimators instead.

## Procedure
1. Reduce each finding to a kind label (failure signature, rule id, exception type + location) - one per line,
   in the order found, or a CSV column.
2. Run the tool. Read P(new) and the next-M forecast together.
3. STILL-DISCOVERING -> another pass is likely to find a new kind; Chao1 says roughly how many remain.
   SATURATED -> stop mining this source with this method; a new method (not more of the same) is the way on.

## The tool
```
python heaps.py findings.csv --column reason --next 100
items 400  kinds 8  singletons 0  doubletons 0
Heaps fit V(n) = 2.2 * n^0.284
Good-Turing P(next item is a new kind) = 0.000
expected new kinds in the next 100 items: 0.79
Chao1 estimate of total kinds: 8.0 (seen 8)
VERDICT: SATURATED
python heaps.py --selftest
```
(the selftest's 8-kind stream). Exit 0 SATURATED, 3 STILL-DISCOVERING.

## Proof (selftest 10/10)
Rarefaction by hand (4 singletons -> 2; {2,2} draw 2 -> 5/3); Chao1 hand case 7.25 and P(new) 3/7; pairs-only
stream not SATURATED; 8 kinds SATURATED with Chao1 8.0; all-new beta 1.000; heavy-tailed kinds beta 0.62;
order-free; CSV with CRLF. Planted 4, caught 4 (rarefaction boundary off by one, Chao1 missing the 2, verdict
and->or, P(new) over kinds instead of items).

## Limits
Heaps' law has no ceiling, so on a closed set it overstates future discovery; that is why the verdict also needs
Good-Turing. Kinds must be labelled consistently - two spellings of one cause count as two kinds.

## Provenance
- skill-foundry dry run 2026-10-16: `heaps-saturation: PASSES ALL GATES` (metaphor BUILD; finder top hit bloom-filter norm 0.16 vs 0.6; no collision; source-labels 1 REAL 1 IMAGINED).
- OUT THERE extra (linguistics / ecology), K_evidence_stats, 2026-10-16.
