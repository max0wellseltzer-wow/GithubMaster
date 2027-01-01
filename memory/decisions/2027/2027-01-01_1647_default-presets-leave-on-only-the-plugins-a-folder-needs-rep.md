---
type: decisions
date: 2027-01-01T16:47:19Z
generated: { by: claude-code, at: 2027-01-01T16:47:19Z }
verified:
sources:
  - loadout/kits/limit/plugins/plugins.lean/install.py
stale_after: 
---
# Default presets leave on only the plugins a folder needs (replaces the 2026-11-17 rule)

Max, 2027-01-01: if plugins waste usage, the default presets must hold only the plugins needed for the task or for general use, in every new session. This replaces the rule of 2026-11-17 (token cost is never by itself a reason to switch a plugin off). Done by plugins.lean --fit in keel and the presets in use/: superpowers, caveman, context7, vercel and expo are off unless the folder's files or config/plugins-kept.txt call for them. Other plugins cost nothing at a keel start and stay. Measure a new plugin with wire_capture(sources='user,project,local') before adding it to COSTLY.
