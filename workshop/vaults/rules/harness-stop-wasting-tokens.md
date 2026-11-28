<!-- copied 2026-11-25 from brain protocols/harnesses/max-rules/stop-wasting-tokens.md (origin/main 5d134a0) for ticket 22; the brain copy is the source -->
---
name: Stop Wasting Tokens
purpose: max-rules
when: Max 2026-10-15 - check whether the data can answer the question before running analyses; report the blocker, keep…
source: C:/Autotrade/claude_components/memory/stop-wasting-tokens.md
---
---
name: stop-wasting-tokens
description: "Max 2026-10-15 - check whether the data can answer the question before running analyses; report the blocker, keep replies short"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 085faced-8dfd-45cc-835a-204df9b7a37a
  modified: 2026-10-15T22:24:00.554Z
---

Asked to "run the tools on the forward record", I downloaded prices and ran 28 tests, including short-horizon coin prediction (already known dead). The real answer was in the first look: the records were nearly empty and had stopped growing. Max: "why so many wasteful tests?" ... "stop wasting tokens dude".

**Why:** effort spent on a question the data can't answer, or that was already settled, is waste. So is a long reply.
**Rule (Max, verbatim):** "no tests unless I ask for them or they improve the software".
**How to apply:** first check whether the data exists and can answer the question; if it can't, say so in a few lines and stop. Run only the tests that serve the known edge (see autotrade-strategy-state, a note of another project, not in this vault), pre-register one metric, keep replies short.
