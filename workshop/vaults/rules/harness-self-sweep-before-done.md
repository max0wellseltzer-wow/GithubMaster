<!-- copied 2026-11-25 from brain protocols/harnesses/max-rules/self-sweep-before-done.md (origin/main 5d134a0) for ticket 22; the brain copy is the source -->
---
name: Self Sweep Before Done
purpose: max-rules
when: Before listing remaining steps or calling work done, scan Max's own words in the transcript yourself (never wait for…
source: C:/Autotrade/claude_components/memory/self-sweep-before-done.md
---
---
name: self-sweep-before-done
description: "Before listing remaining steps or calling work done, scan Max's own words in the transcript yourself (never wait for him to ask)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: beadd1d3-e149-402e-8551-b6ae4c7311b2
  modified: 2026-10-18T18:57:15.661Z
---

Before listing what is left, or saying anything is complete, run the transcript sweep and reconcile it with the open
steps file: `python <scratchpad>/max_msgs.py ~/.claude/projects/C--Autotrade/<session>.jsonl 60` (prints Max's typed and
mid-turn messages, skipping agent hand-backs), plus your own promises in your recent replies.

**Why:** 2026-10-18 Max had to say "I think we have more remaining steps then you just listed, scan the transcript"
(my list had 4 steps; the scan found 19), then "Its odd that you wouldn't just check your self, you know your memory
is not sufficent. Why pretend to rely so much on me?"

**How to apply:** at every "what's left" moment and before every final report: sweep, write the steps to a file with
evidence per tick (skill-maestro-workspace/OPEN_STEPS_*.md style), work it, re-sweep before saying done. Related
(no note of these names in this vault): transcript-mid-turn-messages, keep-working-chain-the-queue; skill: `.claude/skills/skill-maestro/`.
