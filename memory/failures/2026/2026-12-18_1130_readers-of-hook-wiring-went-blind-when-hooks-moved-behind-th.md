---
type: failures
date: 2026-12-18T11:30:43Z
generated: { by: claude-code, at: 2026-12-18T11:30:43Z }
verified:
sources:
stale_after: 
---
# Readers of hook wiring went blind when hooks moved behind the switchboard

2026-12-18: settings.json names only the board; the hooks are slots in .claude/switchboard.json. doctorGHM.runners(), rtk_guard.alive() and fulluseGHM read settings.json alone and reported 11 unrun hooks, RTK off, and 4/10 hooks. Fixed in PR 441. About 40 more files under loadout/ read hooks from settings.json without naming the switchboard; not examined. Any new reader of wiring must read both files.
