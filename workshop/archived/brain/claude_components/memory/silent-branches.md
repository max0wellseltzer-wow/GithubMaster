---
name: silent-branches
description: "Cloud branches that push without posting on #41 never get landed; run plans/silent_branches.py at session start (found 3 lost plans 2026-10-20)"
metadata:
  node_type: memory
  type: project
  originSessionId: cd78402b-8302-43eb-9056-23959be991f5
  modified: 2026-10-20T17:24:01.011Z
---

On 2026-10-20 Max asked whether cloud plans had failed to reach PLAN.md. Three cloud branches (eager-cray,
upbeat-gates, plan-v3-raw) had pushed on 10-15/16 without posting on #41, so the landing inbox never saw them. They
held THE_ONE_PLAN_v8_DETAILED, Max's approved screen-skills spec and the effort-relief network plan. They landed on
main 8e8b158 with PLAN.md §30, which has the full audit and 3 items for Max.

**Why:** the landing inbox reads only #41, so a silent push is invisible.
**How to apply:** at session start, alongside #41, run
`gh issue view 41 --repo max0wellseltzer-wow/Autotrade --comments > mail.txt; python plans/silent_branches.py --mail mail.txt`
from C:\Autotrade. Add reviewed branches to plans/silent_branches_ack.txt (ref + head sha + reason). Submodules are not
scanned by default (pass --repo tv-core etc.).
Related: [[claude-mailbox]] [[open-queue-pointer]]
