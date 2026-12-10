type: grilling
status: open
blocked-by: none

## Question

Should the Stop git check ask once per repo state (patch beside this ticket), which needs the environment's stop-hook-git-check.sh repointed or retired?

Max's yes or no, then repoint. The live Stop hook is the environment's `~/.claude/stop-hook-git-check.sh`, not
this repo's gate: it asked three times in one session about a state a background commit was still settling. The
patch beside this ticket (02-stop-recommit-settle.patch, against check_gate.py at 4154a3d6) makes the gate ask
once per state and stay silent while a git write runs (Linux /proc). It changes nothing until the environment's
Stop hook points at the gate; selftest passed in its worktree, the bench selftests were not finished.

## Max, 2026-12-05: yes. Blocked, not applied

The environment's Stop hook belongs to Claude Code on the web, not to the environment's settings: it is wired by
/root/.claude/launcher-settings.json, and that file denies edits (`Edit(~/.claude/launcher-settings.json)`). No
setting or setup script repoints it, so stop-hook-git-check.sh keeps asking. Applied alone, the patch would make this
repo's gate (already a Stop hook in .claude/settings.json) ask the same four git questions a second time in cloud
sessions, and add them to local sessions that never had them. So the patch stays beside this ticket, unapplied, until
the cloud Stop hook can be changed.
