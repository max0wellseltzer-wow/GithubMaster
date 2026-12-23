---
type: facts
date: 2026-12-19T15:38:49Z
generated: { by: claude-code, at: 2026-12-19T15:38:49Z }
verified:
sources:
stale_after: 
---
# Windows checks: the 5 selftests were fixed by PR 462

2026-12-19: doctorGHM, recall.dupe, route.pastecap (install.py, route_pastecap.py) and route.reader failed only on checks (windows-latest) from 47d030e4 to 97246e27. Commit 18bf49e4 (PR 462, merge aa086aaf) fixed them: USERPROFILE set beside HOME in doctor's made-up home; dupe orphans sorted as text; pastecap test reads the prompt, not str(dict) with doubled backslashes; reader resolves read files from the event's cwd. Windows checks green on master since 2e8515d5 (PR 483). Do not chase them again. macOS checks then failed on guard.running and guard.canary: name match was case-exact and macOS runs python as Python; fixed on claude/practical-keller-dyrj87.
