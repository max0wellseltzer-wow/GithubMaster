---
name: stack-tune
description: Tune a workspace's stack - find pieces the bench says COST or that never spoke, plan the stack without them, re-apply after a yes, then run doctor. Use when a workspace feels heavy or monthly on rent day.
---

# stack-tune

`G` = `ghm` or `python -B {{GHM}}/loadout/ghmGHM.py`.

1. Evidence, in one message:
   ```bash
   python -B {{GHM}}/workshop/bench/retireGHM.py | head -40           # pieces the bench says COST, and why
   python -B {{GHM}}/workshop/bench/fulluseGHM.py --repo <repo>        # hooks that ran, skills invoked
   python -B {{GHM}}/loadout/skills/health/ghm-strings/ghm_strings.py hookbytes <repo>
   cat <repo>/config/stack.txt                                         # what is applied there
   ```
2. Candidates: a COSTS verdict (not "history"/noise lines), or a hook that never ran in 30 days. Not guards.
3. `$G plan <repo> <stack> --without <piece>` per candidate; show the plan and ask.
4. After a yes: `$G apply <repo> <stack> --without <piece>`, then `$G doctor <repo>` must show no fault.
Report `piece | evidence line | removed? | doctor line`.
