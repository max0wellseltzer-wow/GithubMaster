---
type: facts
date: 2026-12-18T12:07:54Z
generated: { by: claude-code, at: 2026-12-18T12:07:54Z }
verified:
sources:
stale_after: 
---
# Start checks must read switchboard.json and startpack.txt, not settings.json alone

2026-12-18: hooks live in .claude/switchboard.json slots and .claude/startpack.txt; settings.json holds only switchboard.py lines. rtk_guard --start and doctorGHM faults() read settings.json only and told false 'RTK IS OFF' and 'code graph' faults. Fixed in PR max0wellseltzer-wow/GithubMaster#448 (doctorGHM.startpack_commands, switchboard_commands). Audit: all 52 pre-switchboard hooks still run; none lost. Any new 'is X wired' check must read all three.
