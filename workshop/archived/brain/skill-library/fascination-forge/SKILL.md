---
name: fascination-forge
description: Turn a fascination (a pattern, an anomaly, a "what if the market...") into a runnable detector that must prove it can see a planted effect, prove it stays quiet on worlds with no effect, and then walk MARKET FIRE's gauntlet into a named kill-log bin - the workspace's three most fascinating harnesses (EVO's noise red team, MARKET FIRE's gates, CAGEWRIGHT's burned answers) fused with its most-used one (the fascination overlay). Use it whenever Max asks for pattern recognition, fascinating or exotic trading ideas, "code that might be helpful eventually", experiments, detectors, signals, anomalies, regimes or edges - and for every experiments/sketches file. Works inside lace-cycle (it is the quantity step's engine).
---

# fascination-forge

A fascination is SELECTION, never a result (the overlay's law, order 41d). This skill is the shortest honest road
from "that's fascinating" to code that can be killed - or survive - on the evidence. The machinery is real code:
`scripts/forge_kit.py` (`armed`, `noise_crowning`, `KillLog`, `burned`); import it from any sketch.

## The forge (one fascination -> one sketch)
1. **NAME THE FASCINATION** as one falsifiable question in plain words ("does a failed breakout predict a reversal?").
   Prefer sources that already exist: a CANDIDATE or QUESTION on `shared/fascination.chain.jsonl`, a line of
   `AI_TRADING_BRAINSTORM_2026-10-07.md`, a harness idea, or a pattern you can see in a real record.
2. **BURN THE OBVIOUS (CAGEWRIGHT).** Write the three configurations anyone would try first (RSI-14 at 30, the
   best-of-sweep lookback, a single indicator) and make them illegal with `burned()` before anything is evaluated.
3. **PLANT THE TRUTH (the armed tripwire).** Build a synthetic world where the effect is REAL and known. The
   detector must find it (`armed()`); if it does not, every other output of the detector is VOID.
4. **STARVE IT (EVO's red team).** Run the detector on many worlds with NO edge (`noise_crowning`, seeded). If it
   crowns an edge more often than alpha + 3 s.e., the detector is BREACHED: fix the detector, never ship its winner.
5. **WALK THE GAUNTLET (MARKET FIRE, with power).** `KillLog.judge`: REAL (needs a pre-registered look against a
   matched null; without enough power it is UNDERPOWERED, not dead) -> KNOWN -> NET of costs -> COUNTERPARTY (an
   observable footprint - volume, flow, timing - never a story) -> RUIN. Synthetic-only sketches stop at REAL = None
   (UNDERPOWERED/unknown) - that is honest, not a failure.
6. **LEAVE IT FINDABLE.** File the sketch under `experiments/sketches/<yyyy-mm-dd>_<name>.py` with the header
   contract (SKETCH (unverified) / what it tries / why it matters here / what record it would read / how a later
   cycle would prove it / ARMED TRIPWIRE / Run line) and a `selftest()` that prints SELFTEST PASS. Its kill-log bin
   goes in the commit message. Never import a sketch from a project; promotion is a separate, test-first cycle.

## Restrictions (always on)
- Standard library only in sketches; deterministic seeds; runtime under ~20 s; no network, no file writes.
- A closed UPPER_CASE status vocabulary; never print a bare number where the answer is unproven.
- Causal only: a value at bar t may use bars <= t; the lookahead deletion test (remove data after t, the value at
  t must not change) is the quickest proof.
- Nothing here trades (D22). A survivor's next step is a pre-registered forward test, decided by Max's rules.

Selftest: `python scripts/forge_kit.py --selftest` (7 hermetic PASS/FAIL checks, exit 0 = all pass; no args still prints SELFTEST PASS).
