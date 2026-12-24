---
name: ghm-start
description: Start a session in a GHM workspace in one pass - what needs Max, rules, health, mailbox, decisions, who writes, goal fence - ending in a 5-line plan. Use at session start, "catch up", "resume" or "where do we stand".
---

# ghm-start

`G` = `ghm` if on PATH, else `python -B {{GHM}}/loadout/ghmGHM.py`. Run these in ONE message (independent):

```bash
python -B {{GHM}}/loadout/skills/carry/ghm-start/ghm_start.py brief .   # the 5 steps below, read-only, at most 15 lines
deck brief                                   # focus, active task, last handoff, open questions (skip if no deck)
$G brief                                     # the goal fence to fill: effort, goal, done when, where, don't
$G clinic                                    # one line per clinician; CLINIC CLEAR when nothing is wrong
python -B {{GHM}}/workshop/bench/fulluseGHM.py --days 30   # how much of GHM is in use (n/a parts say why)
```

What `ghm_start.py brief` covers, in order (`--no-doctor` skips the 30 s doctor, `--offline` skips GitHub):

0. **NEEDS Max** first: unanswered memory asks (`waiting_on: max`) and open-issue posts that ask Max (a `NEEDS: Max`
   line, or prose such as "asked Max to confirm"). These go at the top of your first reply.
1. **Rules.** CLAUDE.md, then `ghm contract`. CONSTITUTION.md is for people and the checkup, not loaded: its tally only.
2. **Briefing.** `ghm sync` (dirty, unpushed, versions), `ghm doctor` (faults), free RAM, the newest `handoffs/` note.
3. **Mailbox.** The repo's open issues and comments (the merge queue board, #467 at the time of writing). Post your
   own findings there; begin a post with `FROM:`, `TO:`, `TOPIC:`, `NEEDS:` lines (`ghm_start.py header draft.txt`).
4. **Decisions.** `memory/decisions/` notes; `ghm_start.py decisions .` lists the last 8. A note is never edited:
   correct one with `memory.py add decisions "<title>" --replaces <path>`. A CLASH is one note replaced by two, or
   two live notes with near-equal titles: say which holds before acting on either.
5. **One writer.** A dirty main checkout may be another session's work: work in a worktree (`claude -w <name>`).
   Cloud sessions work on a branch and post the branch and the exact command for the PC in the mailbox.

Then write the fence line `goal: <one line> | done: <command>` and a plan of at most 5 lines:
goal, done-command, first step, the clinic finding to fix first (or none), the lowest fulluse part worth raising.
Do not read files to learn status; the outputs are the status.
