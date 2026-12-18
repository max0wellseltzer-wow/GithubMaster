---
name: ghm-start
description: Start a session in a GHM workspace in one pass - deck brief, GHM brief and goal fence, health, utilization - ending in a 5-line plan. Use at session start or "where do we stand".
---

# ghm-start

`G` = `ghm` if on PATH, else `python -B {{GHM}}/loadout/ghmGHM.py`. Run these in ONE message (independent):

```bash
deck brief                                   # focus, active task, last handoff, open questions (skip if no deck)
$G brief                                     # the goal fence to fill: effort, goal, done when, where, don't
$G clinic                                    # one line per clinician; CLINIC CLEAR when nothing is wrong
python -B {{GHM}}/workshop/bench/fulluseGHM.py --days 30   # how much of GHM is in use (n/a parts say why)
```

Then write the fence line `goal: <one line> | done: <command>` and a plan of at most 5 lines:
goal, done-command, first step, the clinic finding to fix first (or none), the lowest fulluse part worth raising.
Do not read files to learn status; the four outputs are the status.
