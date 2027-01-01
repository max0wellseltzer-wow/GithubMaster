---
type: decisions
date: 2027-01-01T07:47:20Z
generated: { by: claude-code, at: 2027-01-01T07:47:20Z }
verified:
sources:
stale_after: 
---
# Max pref: no start-size limits; stay conservative by yourself

2027-01-01, Max on the preset start_bytes budgets: delete the limits for now, as long as sessions motivate themselves to stay conservative. So benchGHM --startgate measures and shows growth against the size on record and never fails on it; start text that changes at every start still fails. When you add start text, look at the growth it prints, keep only what is worth its bytes at every start, and say the growth in the PR. Not touched: the core's ceiling (coreGHM.py), which only Max raises.
