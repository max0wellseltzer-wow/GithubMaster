---
type: failures
date: 2026-12-18T19:33:05Z
generated: { by: claude-code, at: 2026-12-18T19:33:05Z }
verified:
sources:
stale_after: 
---
# A runner that stands in for hooks blinds every reader of settings.json

2026-12-18: after the switchboard (switchboard.json slots) and cache.startpack (startpack.txt) took the hooks out of settings.json, three readers went wrong the same day: doctorGHM called 11 pieces unrun; rtk_guard said RTK IS OFF at every start while it ran; subagent_start told subagents one line (no card index, no memory). Each was fixed on its own (doctor switchboard_commands, rtk_guard switchboard(), subagent_start start_commands()). Before trusting a notice that says a hook is missing, check .claude/switchboard.json and .claude/startpack.txt. Other files that read settings hooks are not audited yet.
