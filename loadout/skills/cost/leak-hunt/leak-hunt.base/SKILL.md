---
name: leak-hunt
description: Name the top 3 token leaks of a workspace's last session and the GHM piece or clinician that fixes each. Use after an expensive session or "where did the tokens go".
---

# leak-hunt

`G` = `ghm` or `python -B {{GHM}}/loadout/ghmGHM.py`. Run in one message:

```bash
$G pulse <repo>                 # leaks against the workspace's norm
$G usage <repo>                 # per-session spend
$G clinic <repo> --only pulmonologist,gastroenterologist,orthopedist   # gulps, unused reads, waste by folder
python -B {{GHM}}/loadout/skills/health/ghm-strings/ghm_strings.py hookbytes <repo>   # start bytes per hook
```

If pulse says "no session transcript for this workspace", say so and stop: nothing to rank (common in cloud).
Report exactly 3 rows: `leak | evidence (the printed line) | fix (piece path or needle command)`. Find the piece with
`grep -i <word> {{GHM}}/workshop/maps/PIECES.md`. No leak without a printed line behind it.
