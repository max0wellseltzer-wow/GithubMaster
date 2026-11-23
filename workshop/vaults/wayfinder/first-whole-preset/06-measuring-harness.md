type: task
status: closed
blocked-by: 01, 03

## Question

A harness that runs one task of the task set under each setting being compared and records every measure
from ticket 01 that can be read by code. Done when one task has been run under two settings and both rows
are recorded.

## Resolution

2026-11-22. The harness is the bench's memory exam with arms, not a new tool:
`python workshop/bench/benchGHM.py --exam <repo> --questions <sheet> --arm bare --arm <preset>`. Each question runs in
a fresh copy: `bare` has its .claude/ folder removed, a preset arm gets the preset applied, and hooks stay on. One
JSON row per question per arm goes to `workshop/bench/usage.txt`: the four token kinds, thinking, turns, each tool,
re-reads, refusals, subagents, compactions, wall and model time, hook time before the first request, list-price
cost and the plan's share. Task 1 is `recall-exam.toml` beside this ticket.

First run, haiku, one run per question per arm, so a lead and not a result:

| arm | right | cache read | cache write | out | turns | tool calls | wall s | model s |
|---|---|---|---|---|---|---|---|---|
| bare | 5/5 | 627,060 | 67,997 | 5,799 | 20 | 15 | 102 | 40 |
| solo-recall | 5/5 | 844,809 | 57,485 | 7,058 | 23 | 18 | 249 | 46 |

On short recall questions solo-recall wrote 15% less to the cache but read 35% more, wrote 22% more output and
took 2.4 times as long. Its sessions spent about 28 s more per question outside the model. The plan's share stayed
at 28% throughout, too coarse to see one exam. Found on the way: an exam of a worktree copied its `.git` pointer, so
Graphify's installer wrote four hook files into `C:/GithubMaster/.git/hooks/`. They are inert there because
`core.hooksPath` is `.githooks`; they were left for Max. The copy now gets its own `git init`.

Task 3, the long task, sonnet, one run per arm, 2026-11-22: `long-task/long-exam.toml` on throwaway copies of
C:/Autotrade.3, graded by hidden tests put in after the session ends. Every arm has the same 100k compaction window.

| arm | right | compactions | cache read | cache write | out | turns | tool calls | wall s | model s | list $ |
|---|---|---|---|---|---|---|---|---|---|---|
| bare | yes | 3 | 543,760 | 113,337 | 6,849 | 17 | 13 | 310 | 121 | 0.75 |
| solo-recall | yes | 3 | 636,466 | 79,972 | 6,098 | 18 | 14 | 561 | 102 | 0.58 |

On the long task solo-recall wrote 29% less to the cache, read 17% more, wrote 11% less output, cost 23% less at
list price and spent 16% less time in the model, but took 1.8 times as long: about 270 s more outside the model,
cause not measured. Both used only Bash and Read. The preset's own cost showed up: solo-recall's session reported
that Autotrade.3's `tools/check.py` fails its filing check on the `fractal-out/` folder that fractal.base makes.
Checked: the repo's `tools/filing_check.py` allows `graphify-out` at the root and not `fractal-out`. One run each,
so a lead and not a result.

Task 4, resume after /clear, sonnet, one run per arm, 2026-11-23 (`long-task/resume-exam.toml`, tools off as in
task 3). Session 1 gets the whole task and is told to stop after step 3 with a handoff; session 2 is told only that
work was left.

| arm | session | right | compactions | cache write | cache read | out | turns | wall s | list $ |
|---|---|---|---|---|---|---|---|---|---|
| bare | 1 | yes | 4 | 99,298 | 828,392 | 8,092 | 28 | 582 | 0.77 |
| bare | 2 | yes | 1 | 1,228 | 51,336 | 83 | 1 | 1,480 | 0.33 |
| solo-recall | 1 | no | 4 | 17,507 | 352,502 | 1,538 | 8 | 1,850 | 0.89 |
| solo-recall | 2 | no | 0 | 861 | 44,749 | 280 | 1 | 272 | 0.07 |

bare passed; the break cost $1.10 against $0.75 in one session, 47% more. solo-recall failed: session 1 compacted
four times in eight turns, and session 2 asked "Tell me how you want to continue" instead of working. Not decoded:
the harness kept no transcripts then, and bare's one-turn session 2 taking 1,480 s is unexplained too. Every run now
keeps its whole stream and the row names the file (`transcript`). Both arms are to be run again with tools on.
