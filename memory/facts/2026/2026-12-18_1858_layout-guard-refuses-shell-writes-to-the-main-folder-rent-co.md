---
type: facts
date: 2026-12-18T18:58:28Z
generated: { by: claude-code, at: 2026-12-18T18:58:28Z }
verified:
sources:
stale_after: 
---
# Layout guard refuses shell writes to the main folder; rent counts only hook content

2026-12-18, PR 441. (1) guard.py main_refusal() is asked for Bash targets too: a redirect, cp or Python heredoc onto a tracked path of GithubMaster's main folder is refused, also from a worktree by absolute path or ../. Git commands, scratch/ and .claude/worktrees/ stay free. Edit in a worktree, then git merge --ff-only in the main folder. (2) A hook record's stdout in a transcript never reaches the model's context; only its content field does (usage deltas of a 218-turn session). switchboard.py rent counts content and a refusal's blockingError text. (3) doctorGHM.as_run(repo, settings) is settings.json with the hooks table as it runs; twin rules use it. (4) A selftest that builds a shell command from a temp path must shlex.quote it: the bench's temp folder has a space in its name. (5) Not fixed: ghmGHM.unwire (uninstall) compares settings.json groups only, so in a workspace with a switchboard it may leave the piece's slots behind; unverified. physiotherapistGHM times the board as one command per event.
