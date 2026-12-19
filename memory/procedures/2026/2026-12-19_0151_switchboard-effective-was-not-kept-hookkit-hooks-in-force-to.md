---
type: procedures
date: 2026-12-19T01:51:18Z
generated: { by: claude-code, at: 2026-12-19T01:51:18Z }
verified:
sources:
stale_after: 
replaces: memory/procedures/2026/2026-12-18_1153_ask-switchboard-effective-repo-what-a-workspace-has-wired-ne.md
---
# switchboard.effective was not kept: hookkit.hooks_in_force(top) is the one reader of hook wiring

2026-12-19, PR 441 merged with master: master already had hookkit.hooks_in_force(top) (settings, switchboard slots that are not off, start-list lines), so PR 441's switchboard.effective(repo) and its callers (doctorGHM.as_run, the switchboard() loaders in doctor_cloud, herdr_guard and ghm_strings) were taken out and the callers ask master's reader. Not kept with it: herdr_guard's check that the board file a workspace runs is byte for byte the known switchboard.py. Kept from PR 441: the layout guard's shell-write refusal, rent counting only what reaches the context, and its selftest cases.
