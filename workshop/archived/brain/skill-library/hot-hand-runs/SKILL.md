---
name: hot-hand-runs
description: Test whether a forward record's hits are independent or come in streaks before any hit-count test trusts them - count Wald-Wolfowitz runs against their exact mean and variance, compare P(hit after hit) with P(hit after miss) under a seeded permutation of the same sequence (which also cancels the finite-sample hot-hand bias), and turn the lag-1 autocorrelation into the number of independent outcomes the record is really worth; STREAKY, ALTERNATING or INDEPENDENT. Use this whenever Max runs an SPRT, binomial test or hit-rate claim on forward hits, a forward signal's hits seem to arrive in clusters, overlapping horizons or one market regime may tie consecutive outcomes together, or before quoting "N hits out of M". Pairs with forward-pipeline, sprt-sequential and hac-forward.
---
# hot-hand-runs

## The pitch [IMAGINED]
Basketball fans swear a shooter who made three in a row is "hot". Statisticians answered by counting runs: if
makes and misses are independent, the number of streaks has a known distribution. Too few runs means the hand
really is hot - outcomes cluster.

## The mechanism [REAL]
Runs R in a 0/1 sequence with n1 hits and n0 misses: E[R] = 1 + 2 n1 n0 / n, Var[R] = 2 n1 n0 (2 n1 n0 - n) /
(n^2 (n - 1)). The lag-1 difference P(hit | hit) - P(hit | miss) is tested by shuffling the same sequence, which
keeps n1 and n0 and removes the Miller-Sanjurjo small-sample bias of conditional rates exactly. With lag-1
autocorrelation rho the record is worth about n (1 - rho)/(1 + rho) independent outcomes. Why it matters here: the
forward lane scores binary hits with SPRT and binomial-style tests (forward-pipeline), and both assume independent
hits. A trend signal's hits cluster by regime and overlapping horizons tie neighbours together; a streaky record of
30 hits can be worth 10, and the SPRT then stops far too early. hac-forward fixes the t for continuous returns; this
checks the binary record the SPRT actually consumes.

Closest live skill and the difference: the metaphor gate found nothing above 50%; finder top hit sprt-sequential
(norm 0.23) runs the sequential test that assumes independence - this is the check of that assumption.

## Procedure
1. Export the forward hits in time order (1/0, true/false or hit/miss per line), or point `--field` at the hit
   field of the ledger JSONL with `--time-field` to sort.
2. Run the tool. INDEPENDENT (exit 0): the hit-count tests stand. STREAKY or ALTERNATING (exit 1): do not quote the
   SPRT or binomial p as is - use the effective count, score blocks instead of single outcomes, or move to the
   continuous-return test (hac-forward).
3. Exit 2 refuses fewer than `--min-n` outcomes (default 10), a record with only hits or only misses, a value that
   is not a hit or a miss.

## Tool
```
python hot_hand.py hits.txt [--field hit --time-field asof] [--sims 4000] [--seed 1] [--alpha 0.05] [--json]
  hot-hand-runs: STREAKY  (permutation p 0.007748 at alpha 0.05)
    30 outcomes, 16 hits; runs 8 vs 15.9 expected (z -2.96)
    P(hit | hit) 0.75   P(hit | miss) 0.23
    lag-1 rho +0.50 -> worth about 10 independent outcomes for an SPRT or binomial test
python hot_hand.py --selftest     # 12 PASS lines, SELFTEST OK
```
(Demo sequence is invented.) Read-only.

## Proof
Selftest 12/12. Planted 8, caught 8 (runs off by one, runs variance over n^3, ALTERNATING never reported, one-sided
permutation, effective n ignored, one-valued record let through - caught by a crash, not a FAIL line - time sort
removed, P(hit | miss) conditioned on the wrong element).

## Provenance
skill-foundry dry run 2026-10-16: `hot-hand-runs: PASSES ALL GATES (dry run - nothing created)` (top finder hit
sprt-sequential norm 0.23).

Pairs with forward-pipeline, sprt-sequential, hac-forward, markov-chain.
