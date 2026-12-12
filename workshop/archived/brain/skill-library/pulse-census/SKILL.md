---
name: pulse-census
description: One liveness table for four kinds of thing that rot quietly - skills (last Skill call or typed /name in any transcript, plus how many other skills mention a never-used one), sessions (last real message per transcript), Windows scheduled tasks (schtasks Last Run Time, Last Result, Next Run Time; FAILING on a non-zero result) and git branches (age, merged into main) - each row ALIVE / QUIET / DEAD with the undo-safe next step (archive, never delete). Use this whenever Max asks what is still alive, which scheduled jobs failed, whether the nightly ran, which skills nobody uses, which sessions are open, or before any cleanup of skills, branches or tasks. Reads only; closing, archiving or deleting is Max's call (session-undertaker, skill-retire, the branch rule).
---

# pulse-census

## The problem
Tonight's cleanup asked the same question four ways - which sessions are idle, which skills are unused, which
branches are stale, did the nightly run - and each answer was a fresh hand search. A thing that died quietly (a
scheduled task returning 1 every day) is seen only when someone happens to look.

## Procedure
1. Run the part you need:
   ```
   python pulse.py tasks                      # scheduled tasks, non-Microsoft
   python pulse.py sessions [--top 20]        # transcripts touched in the last 3 days
   python pulse.py skills [--days 60]         # used vs never; never-used sorted by dependents
   python pulse.py branches [REPO ...]        # default C:/Autotrade
   ```
2. Report FAILING tasks with their raw Last Result code - do not guess the cause; open the task's log or ask.
3. DEAD or MERGED rows are candidates, never actions. Branches follow Max's rule (archive/<branch>, check the sha,
   delete only if he listed it). Skills go through skill-retire. Sessions go through session-undertaker.

## Proof
`--selftest` 7/7 PASS. Live 2026-10-27 01:50 ET: `tasks` shows FAILING harvest-fred (result 1), tv-harvest-live and
tv-harvest-mt5 (result -2147020576), ClaudeUnattendedAudit (1), AutotradeNightlyYahooOnce (1); AutotradeNightly
last ran 10/24 (QUIET). `branches`: 4 unmerged wip/land branches, 9-15 days old. `sessions`: 5 transcripts active
in the last half hour.

## Limits
Skill use counts Skill tool calls and typed `/name` only; a skill whose script is run directly is not seen (look in
Bash commands for `skills/<name>/`). Task dates are parsed in the US format schtasks prints on this PC.
