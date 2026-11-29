---
name: effort-relief-skill
description: "Max's \"AI Effort-Relief Network\" pastes live as the effort-relief skill (23 prompts + design_state.md); the reuse trial result and what the relief lenses are"
metadata:
  node_type: memory
  type: project
  originSessionId: e4e41a0f-42a7-4e30-a0b2-d3b2eda5ee8f
  modified: 2026-10-10T05:40:24.310Z
---

C:\Autotrade\.claude\skills\effort-relief (root 50bbf84, 2026-10-10): every effort-relief paste Max sent, as runnable
prompts bound to Autotrade, plus design_state.md (the iterative record: read first, append dated sections, rejected
ideas keep reasons). Max liked the skill form ("oh a skill? wonderful Idea"). When he pastes more design prompts or
idea lists, add them as prompts there and update design_state, rather than answering ad hoc.

Code it produced (tv-core 223cd16): tv_core.certificate (graph, use_by, OPEN shelf, speed quarantine, surprises) and
tv_core.relief (next_step, why_not, blast_radius, proof_debt, semantic_diff, half_life, simulate, passport, reproduce,
retirement). Trial (experiments/effort_relief_trial.py): certificate reuse never wrong; a naive cache was wrong 174/400;
bookkeeping 26-113 ms/task, growing with the chain, because each call re-verifies every hash. Fix route = sealing,
NOT a verification cache (that weakens tamper evidence).

**Why:** Max wants code from his idea pastes, but the house rule is that only ideas that map onto a real primitive
with a deterministic test get built.
**How to apply:** the next step is wiring ONE real producer through reuse_or_compute; no live certificates.chain exists
yet, so every lens is unexercised on real data. See [[code-cage-skill]], [[no-repeat-questions]].
