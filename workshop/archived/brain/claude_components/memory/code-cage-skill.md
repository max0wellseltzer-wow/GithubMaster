---
name: code-cage-skill
description: "code-cage skill (C:\\Users\\Max\\.claude\\skills\\code-cage) - Max's CAGEWRIGHT restrictions applied to coding; use for non-trivial Autotrade code; iteration-1 eval results; temp-work rescue folder"
metadata:
  node_type: memory
  type: project
  originSessionId: e4e41a0f-42a7-4e30-a0b2-d3b2eda5ee8f
  modified: 2026-10-09T08:52:36.452Z
---

Built 2026-10-09 (max-17) at Max's request ("use a skill that causes you to implement restrictions upon yourself" for magnificent/efficient code). `code-cage`: PLAIN (autopilot answer + 3 burned moves) -> CAGE (<=3 bars from references/bars.md, 22 bars) -> PRE-CHECK (plain illegal? door open? spark) -> BUILD inside the ANCHOR (L0/L1 invariants, pen, tests.json, :00-:17 quiet) -> RECEIPT (`scripts/cage_receipt.py <repo> [base]`, read-only AST+git diff metrics) + RENT (if not clearer than plain, ship plain; cage LOST is a valid outcome).

Iteration-1 eval (scratchpad code-cage-workspace, n=1 each): with skill 12/12 vs baseline 10/12 assertions; smaller code (guard tests 48 vs 93 lines; forward health +71 vs +168); equal token cost. Baseline forward had richer output. Skill run found a LIVE guard gap: `sed --in-place`, `sed -Ei`, `perl -pi` on protected files are allowed (hooks.py:169) - not yet fixed (needs pen + errata).

Temp scratchpads were scanned; orphaned work copied to C:\Users\Max\Autotrade_rescue_2026-10-09\ (MANIFEST.txt, sha256): campaign.py (the "lost" EV-CAMP runner), power_curve.py, C02 sketches, f3_lag, rules_triage (C1-C13 contradictions), sweep2 survivors, sim03 (evaluate.py null FPR 0.23 with overlapping trades). Landing them is pen work.

**Why:** Max wants constraint-driven craft, honestly measured (philosophy 16: measure the AI, don't trust it).
**How to apply:** invoke code-cage for non-trivial Autotrade code; report PLAIN->DOOR, gains, bent/lost bars, mutants killed. Related: [[autotrade-wiring]], [[spark-protocol]], [[finders-discipline]].
