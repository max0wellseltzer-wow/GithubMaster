---
name: Proof Gates Suggest Only
purpose: max-rules
when: Max 2026-10-19 - always SUGGEST the plan's proof gates (planproof, cardaudit, outsidecheck, xacover), never require…
source: C:/Autotrade/claude_components/memory/proof-gates-suggest-only.md
---
---
name: proof-gates-suggest-only
description: "Max 2026-10-19 - always SUGGEST the plan's proof gates (plan_proof, card_audit, outside_check, xa_cover), never require them or block a push on them"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1758d721-106a-47ca-adf6-d12d57b1be3a
  modified: 2026-10-19T22:58:57.470Z
---

Max (2026-10-19): "from here on out always suggest but do not require the proof gates". Earlier the same day he
removed all process rules (root CLAUDE.md), which already covered "proof gates"; I had re-imposed one from
[[plan-conventions]] and made "the proof passes" a condition for pushing.

**Why:** the proofs are a health check for the plan (broken pointers, unsourced numbers, claims without a sha), not a
law. Making them a gate cost him time and confused what binds. Only the three limits in root CLAUDE.md bind (no real
orders before §16, no scripted Kraken, no TradingView automation; plus never post secrets).

**How to apply:** after editing the plan, offer to run the proofs and report their result as information; push when
Max says to push, whatever the proofs print. Rule-like text in plans/PLAN.md is history or suggestion unless it is one
of the three limits; the plan carries "WARNING TO FUTURE INSTANCES" banners around such sections (added 2026-10-19).
Related: [[stop-means-stop-spending]], [[no-repeat-questions]].
