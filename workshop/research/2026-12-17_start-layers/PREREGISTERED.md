# Pre-registered before any result of these runs was seen (2026-12-17 ~22:30 UTC)

Question: which start context / preset is best for new Claude Code sessions (quality first, then tokens, then $/weekly).

Benches
1. SWE-bench Verified (industry standard, official Docker harness grades). 10 instances, seed 20261217, 5 human-rated
   "1-4 hours" + 5 "15 min - 1 hour" (plan.json). Sonnet. One run per arm per instance; arm order shuffled per instance.
2. tally-resume (held out: written today, no preset ever tuned on it). Two sessions split like /clear; rulings
   (one a self-correction, two contradicting the README) only in session 1; graded by a hidden code test, 8 checks.
   MemoryArena-style: memory must drive later actions. Sonnet, 2 rounds, shuffled order.
3. In-sample, secondary only: wide-resume (sonnet x2) and headroom (haiku x3) from GHM's own sheets. headroom is the
   sheet soup-champion was bred on and x-apex scored best on: expect it to flatter them.
4. Start context: first-request prompt tokens per arm (one-turn haiku session in tally).

Primary metric: tasks solved (SWE resolved; tally checks). Secondary: total billed tokens and list $ per task and per
solved task. Paired by instance; report paired differences, not pooled means (Miller 2024, "Adding error bars").
With n=10, differences of 1-2 tasks are noise; only a gap of 3+ resolved, or a cost ratio consistent across most
instances, counts as a finding.

Predictions
- x-apex: cheapest per session, but loses on tally-resume (no Agent/Task/Skill tools, low effort, 5m cache).
- soup-champion (today's default for new sessions): about bare on quality, modest saving; nothing for memory.
- spark-long: best of the existing presets on tally-resume (rulings file + packet), costs more than lean-bone.
- lean-bone: cheapest of the quality-preserving ones on SWE.
- bare:ledger vs bare: ledger raises tally checks (the layer was built for exactly this).
- lean-bone:atlas:ledger:proof: highest quality overall; atlas cuts SWE exploration on small repos only.
