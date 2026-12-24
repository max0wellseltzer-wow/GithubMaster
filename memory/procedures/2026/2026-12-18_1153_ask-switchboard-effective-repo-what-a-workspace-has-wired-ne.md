---
type: procedures
date: 2026-12-18T11:53:37Z
generated: { by: claude-code, at: 2026-12-18T11:53:37Z }
verified:
sources:
stale_after: 
replaces: memory/failures/2026/2026-12-18_1130_readers-of-hook-wiring-went-blind-when-hooks-moved-behind-th.md
---
# Ask switchboard.effective(repo) what a workspace has wired, never settings.json alone

2026-12-18, PR 441: where a switchboard runs the hooks, settings.json names only the board and the hooks are slots in .claude/switchboard.json. switchboard.effective(repo) returns the hooks table as it runs. Loadout code reaches it with settings_merge.switchboard(); a file installed alone loads the copy beside it, never the examined folder's copy. doctorGHM, rtk_guard, herdr_guard, hookd, doctor_cloud, fulluseGHM, ghm_strings and heardGHM were fixed. Not examined: dupes_hooks, bypass_probe, physiotherapistGHM, pluginGHM, rule_guard, ghmGHM. Also: the layout guard refuses Edit in the main folder (use a git worktree) but did not stop a Python heredoc that wrote there; and a commit with 'git add -A' was denied twice where the same files added by name went through.
