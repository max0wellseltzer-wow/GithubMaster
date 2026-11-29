---
name: research-spine
description: Compose EXPLORE findings into believable ones with a four-part spine - a settlement/ground-truth store, a high-recall candidate generator, a precision gate, and a forward out-of-sample scorer - wired by a nerve center that proves they interoperate with one end-to-end integration selftest, so nothing becomes belief except forward. Use when building research infrastructure, when a finding must become trustworthy rather than just interesting, when wiring several verified components together, and when Max says spine, nerve center, pipeline, promote findings, or ground truth. The capstone of the honest-research series.
---

# research-spine

An EXPLORE finding is a lead. Belief needs structure, not enthusiasm - and the structure is four parts that each pass their own test, wired so the seams are tested too.

## The four components (each independently verified, then composed)

1. **Ground-truth store** - the versioned record of realized outcomes. Every score is measured against it; nothing is ever scored against ad-hoc numbers. (`settlement_truth_store.py`)
2. **Candidate generator** - high recall; proposes leads (cross-venue matches, anomalies, pairs). Output is `REVIEW_REQUIRED`, never an action. (`entity_resolver.py` - see **candidate-then-gate**)
3. **Precision gate** - parses the hard criteria and rejects look-alikes; turns a lead into `CONFIRMED_REVIEW` or `REJECTED`. (`resolution_criteria.py` - see **candidate-then-gate**)
4. **Forward scorer** - the ONLY exit from EXPLORE: register-freeze-with-hash / log timestamped predictions (no backdating) / score out-of-sample against the store. (`forward_scorer.py` - see **forward-score**)

## The nerve center and the integration selftest

A nerve center wires the four and proves they interoperate with a single **end-to-end integration selftest** on synthetic data in temp dirs - not just four separate unit selftests. An architecture is not done until the SEAMS are tested together (the store's output shape feeds the scorer; the generator's pairs feed the gate). (`nerve_center.py`, 4/4.) Capture the map in a `SPINE_ARCHITECTURE.md` that states the honest contract.

## The contract the spine fixes

1. **A generator match is a lead, not a trade** - it passes the precision gate, then a human/LLM read, before any capital.
2. **Ground truth comes only from the store** - never ad-hoc numbers.
3. **Belief is earned forward** - register, log, score OOS. An in-sample EXPLORE result is not promoted until it clears a forward run.

## A signal's lifecycle

`EXPLORE finding` -> `register` (freeze + pre-reg hash) -> `log` forward, no backdating -> outcomes resolve in the store -> `score` OOS -> a track record -> **explicit human go-live** with size + loss caps (paper only until then; see **paper-only**). Never automatic.

## How to build research infra (the order)

Build each piece to pass its own selftest (**plant-the-bug** the seams), THEN wire with an integration selftest, THEN write the contract map. Not the reverse.

## Proof (this workspace, 2026-10-13)

`experiments/{settlement_truth_store,entity_resolver,resolution_criteria,forward_scorer,nerve_center}.py` + `SPINE_ARCHITECTURE.md` (landed `4b9a28c`/`5615580`/`a6ca5d8`). Per-module selftests all pass; the nerve-center integration selftest is 4/4; the criteria gate lifted cross-venue precision 0.50 -> 1.00. The one replicated edge was registered for forward scoring, not believed outright.

## The tool (ships with this skill)

```
from spine_check import check
check({"prereg_committed": True, "registered": True, "forward_predictions": 30,
       "truth_source": "store", "scored_oos": True, "human_golive": False})
python spine_check.py --selftest   # 6/6
```
`spine_check.py` turns the spine's contract into a gate: given what has happened to a signal it reports the furthest stage legitimately reached and every violation (scored without registration, in-sample passed off as OOS, truth not from the store, live without a track record or human go-live).
