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
