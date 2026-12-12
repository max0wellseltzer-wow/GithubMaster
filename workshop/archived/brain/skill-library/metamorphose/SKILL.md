---
name: metamorphose
description: Move an artifact through ordered lifecycle stages while keeping its identity fixed - re-bodied at each stage (lead to candidate to registered to scored to play), with skips and regressions refused. Use this whenever Max tracks something through a pipeline/lifecycle/funnel, promotes a finding stage by stage, wants one object to change form without losing its identity, or asks to advance/promote/transition an item and guarantee the steps can't be skipped - and, with the going-back-allowed option, a maturity model / readiness level / recovery stage that climbs one step at a time but an incident or disturbance can SET BACK ("what stage are we at, and what does a setback do?"; ecological succession). A reproduction-family skill (metamorphosis); pairs with research-spine, forward-score and ratchet.
---

# metamorphose

A caterpillar, pupa, and butterfly are one organism wearing three bodies - and you cannot skip from egg to butterfly. Research artifacts live the same way: a lead, a registered signal, a scored track record, and a play are one thing re-bodied at each stage. This enforces the two rules that keep a lifecycle honest: identity is preserved across every stage (so you always know it's the same artifact), and transitions advance exactly one stage - no leaping ahead, no quietly regressing.

## The tool (ships with this skill)

`metamorphose.py` - pure stdlib, deterministic, selftest 6/6:

```
from metamorphose import new_artifact, metamorphose, STAGES   # STAGES = lead,candidate,registered,scored,play
a = new_artifact("rev-2026", {"note": "..."})
a = metamorphose(a, new_body={"prereg_hash": "..."})          # lead -> candidate; identity unchanged
python metamorphose.py --selftest
```

- **new_artifact(seed_id, body)** stamps a stable identity hash from the seed id.
- **metamorphose(a, new_body, to_stage=None)** advances exactly one stage into a new body; a skip or regress raises, and so does advancing past the final stage.

## Why forbid skips

A finding that jumps from "lead" straight to "play" skipped the stages where it was supposed to earn belief (registration, forward scoring). Forbidding the skip is what makes the lifecycle mean something - each body is earned from the one before. Override `STAGES` for a different lifecycle (a deploy pipeline, an onboarding funnel); the identity-and-no-skip guarantee is the reusable part. This is the lifecycle `research-spine` describes, made a checkable object.

## Going back allowed: setbacks (merged from succession)

When regression is REAL (an incident costs you stages and you must track rebuilding), use the `Succession` option instead of the one-way `metamorphose`: still forward exactly one step (no skipping), but `disturb` sets it back.

```
from succession import Succession
s = Succession()          # default stages: bare -> pioneer -> shrub -> young-forest -> climax; pass stages=[...]
s.advance()               # mature one stage (False if already at the final stage)
s.disturb(severity=2)     # knocked back 2 stages, floored at the earliest
python succession.py --selftest   # 6/6
```

Pick: one-way with preserved identity -> `metamorphose`; set-back-able maturity -> `Succession`; a single value that only moves forward -> `ratchet`.
