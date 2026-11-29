---
name: supernova-seed-priors
description: Turn every killed edge into a prior for the next generation of candidates - each tag a dead or surviving edge carried (family, horizon, universe, cost model...) gets a Beta(1 + survived, 1 + killed) posterior, and each new candidate is ranked by the survival odds its tags inherit (base log-odds plus each known tag's deviation), with the kill causes that weigh on it, RE-TREAD when its exact tag set already died and HEAVY-ASH when its prior is under half the base rate. Use this whenever Max or a session proposes new edges, signals or screens after earlier ones were killed, asks "have we tried something like this", "what does the graveyard say about this idea", or orders a backlog of candidates to test next. Paper-only research. Pairs with dead-lane-check, fascination-forge, significance-budget and pre-register.
---

# supernova-seed-priors

Catalogue name: `supernova-seed-priors` (#34, "survivor-court x fascination-forge": stellar death seeds the next generation).

## The problem

CATALOG_JUDGED.md row 34 (2026-10-16) says killed edges "only block reruns today". dead-lane-check stops an exact repeat. Nothing turns the graveyard into a prior, though. On 2026-10-13 the research spine closed reversion as cost-killed, and a reversion-on-small-caps candidate proposed later started from the same blank slate as a trend-on-crypto one. The kills should tilt the next generation before any compute is spent.

## Procedure

1. Write `outcomes.jsonl` with one line per judged edge: `{"id", "tags": {"family": ..., "universe": ..., "horizon": ...}, "outcome": "KILLED"|"SURVIVED", "cause": "costs"}`. Tags can also be a list.
2. Write `candidates.jsonl` with the new ideas and their tags.
3. Run the tool. The candidates come back sorted by prior survival, with labels:
   - **RE-TREAD**: an exact repeat of a dead tag set. Do not run it unless something material changed.
   - **HEAVY-ASH**: its tags share a lot of deaths.
   - **SEEDED**: has history in either direction.
   - **VIRGIN**: no history, so it sits at the base rate.
4. Spend the test budget top-down. The prior orders the work; it is not evidence about the edge.

## Tool

```
python seed_priors.py outcomes.jsonl candidates.jsonl
python seed_priors.py outcomes.jsonl candidates.jsonl --json
python seed_priors.py --selftest
```
Output (demo graveyard): `base survival rate 0.300 from 6 deaths`, `0.875 SEEDED c_trend_crypto <- family=trend +1.25 (2s/1k ...); universe=crypto +1.54`, `0.300 VIRGIN c_new`, `0.053 RE-TREAD c_rev_small <- universe=smallcap -1.10 (0s/6k {'costs': 6}); family=reversion -0.94 ... same tags as killed ['k0', ...]`.

Selftest: 8 checks (killed tags rank last, RE-TREAD, trend above base, unseen tags give exactly the base rate, the 0..1 range, causes carried, list tags, JSONL read). **Planted 1, caught 1.** Inverting the KILLED test turned 4 checks red.

## Limits

Tags are treated as independent (naive-Bayes style), so correlated tags count twice. The Beta(1,1) prior per tag is a judgement call. A prior is not a test: a HEAVY-ASH idea can still be right.

Pairs with dead-lane-check (blocks exact reruns), fascination-forge (builds the detector), significance-budget and pre-register.

## Provenance

`skill-foundry dry run 2026-10-16: supernova-seed-priors: PASSES ALL GATES`. Finder top hit: wave-yield, norm 0.17.
