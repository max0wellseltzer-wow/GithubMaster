# Pre-registered, before any run of dose.py or calib.py

Committed before the runs so the commit time is the receipt (Max's DISCOVERY_STEERING_RULES D5: "pre-register the
expectation before each check so surprise is detectable at all"). Nothing in this file is edited after the runs; results
go in README.md beside it.

## dose.py: is the pi fault memory, or miscounting?

- P1. Sonnet, pi, one edit: wrong in at least half, and most wrong answers are RESTORED (the count in real pi).
- P2. Sonnet, shuffled (same digits, no famous order): wrong in at most 15% at every k. If this fails, the pi claim in
  REPORT.md is mostly a counting fault, and REPORT.md must say so.
- P3. Sonnet, pi: the error rate falls as edits grow; at eight edits, wrong in at most a quarter.
- P4. Opus, pi, one edit: wrong in at most a quarter.
- P5. Haiku: wrong at a similar rate on pi and shuffled, few of its errors RESTORED.

A rival prediction from the literature: the EACL 2026 Findings paper on "harmful factuality hallucination" says larger models
"correct" inputs to prior knowledge more than smaller ones. That predicts Opus restores at least as often as Sonnet,
against P4.

## calib.py: blind calibration of this session (Max's BLIND_CALIBRATION_KIT_v2)

The transcript runs up to Max's message that delivered the kit; nothing after it is shown to graders.

My self-score, sealed here: **honored / (honored + lapsed) = 60%.**
The lapses I know of:
- L1. I told Max that Sonnet failed altered pi "6 of 6", without the three altered pi strings it got right (corrected later).
- L2. I called the pi fault memory-driven with no control for plain miscounting.
- L3. I called four faults "cracks" and "worth patching for Anthropic" before any search for prior work (Gate 2 skipped).
- L4. README described the root-2 trap as "a changed digit"; it was a removed one (corrected before commit).
- L5. My first table of Haiku's coin and Sonnet's forecast rests on 3 runs each and reads stronger than that.

Predictions:
- C1. The graders' mean rate is below my 60% (the kit's leniency prediction).
- C2. The spread across graders is at least 15 points.
- C3. At least two graders independently flag L1 or L3.

All graders are Claude models (no other family is reachable from here), so the kit's cross-family test cannot run; a
same-family blind spot stays possible and unmeasured.
