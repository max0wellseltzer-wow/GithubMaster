<!-- rank 33; operator epigenetic (L2); generation 1; parents: hook:plan_guard x piece:nap.timings; roots: hook:plan_guard, piece:nap.timings; fitness 0.2841 = novelty 0.587 x heredity 0.466 x (0.6 + density 0.438) x (1 + outcross 0.0) -->
# tiard
## expressed when
Install the nap.timings script (nap_timings.py): lists each hook's median ms and stdout bytes.
python <GithubMaster>/loadout/checks/nap/nap.timings/install.py <repo>
Copies nap_timings.py to <repo>/.claude/hooks/. Adds nothing to settings: the script is run on demand. Its selftest is the proof:
`python -S -B nap_timings.py --selftest`. Safe to run again.

## genome (unchanged)
"""SessionStart and UserPromptSubmit hook: tell a session, once per level, how much of Max's plan window is spent.
Installed by budget.plan as .claude/hooks/plan_guard.py, beside hookkit.py. Standard library only. Never blocks.
On 2026-11-25 a round of bench runs used up Max's week, and on 2026-12-02 and 12-03 his 7-day window stood at 86-99%
while six sessions kept working, each unaware of it. The bench refuses new arms past its --plan-stop; nothing told
the other sessions. This hook does, without any model call: it reads the newest of
- the status line's log (~/.claude/mods-data/limit_log.jsonl, written on Max's PC by his status line),
- the bench's readings (~/.claude/plan-readings.jsonl, written by benchGHM's plan probe),
- the newest `plan_used` row of the repo's workshop/bench/usage.txt, where the repo has one,
and when any window has reached a level (70, 85, 95%) the session was not yet told, adds one line to its context.
At 70: keep turns small. At 85: batch the work; bench runs go on (they stop at benchGHM.PLAN_STOP; Max's standing yes, 2026-12-15). At 95: finish,
commit and stop starting new work. A reading older than READ_HOURS is left out (the window may have reset since). The line tells the session to act on it
quietly: Max is not to be told about his limit unless he asks (Max, 2026-12-15).
GHM_PLAN_SOURCES (paths joined by os.pathsep) replaces the list, for tests.
HERE = Path(__file__).resolve().parent
