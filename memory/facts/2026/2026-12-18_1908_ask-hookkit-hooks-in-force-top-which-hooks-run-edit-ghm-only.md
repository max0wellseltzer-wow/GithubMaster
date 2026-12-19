---
type: facts
date: 2026-12-18T19:08:33Z
generated: { by: claude-code, at: 2026-12-18T19:08:33Z }
verified:
sources:
stale_after: 
---
# Ask hookkit.hooks_in_force(top) which hooks run; edit GHM only in a worktree

2026-12-18, PR max0wellseltzer-wow/GithubMaster#448: hooks are listed in settings.json, settings.local.json, switchboard.json slots and startpack.txt. loadout/kits/hookkit.py hooks_in_force(top) reads all four; 17 readers were fixed to use it (or an inline equal in the standalone guards rtk_guard, herdr_guard). Never read settings.json alone to ask if a hook is wired. Still settings-only: settings_merge.rewire/start_hook, rule_guard install, hook_preflight, bypass_probe, subagent_start, ghm_strings, pulseGHM text. Also: the layout guard refuses Edit in the main folder (helpers were blocked); a Bash python heredoc that writes files slipped past it early in that session. Work in .claude/worktrees/<name>, commit, merge --ff-only.
