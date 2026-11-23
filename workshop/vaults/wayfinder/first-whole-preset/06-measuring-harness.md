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

Leave-one-out on the long task and the resume task, sonnet, one run per arm, 2026-11-23. Token counts and cost
are from `modelUsage` (whole run). `lean-long~X` is lean-long with piece X removed.

| arm | task | right | compactions | cache write | cache read | out | turns | cost $ |
|---|---|---|---|---|---|---|---|---|
| bare | long | yes | 1 | 80,183 | 1,557,161 | 14,327 | 2* | 0.630 |
| lean-long | long | yes | 0 | 106,129 | 554,582 | 6,468 | 19 | 0.545 |
| lean-long~tools.lean | long | yes | 1 | 55,110 | 600,866 | 10,480 | 16 | 0.393 |
| lean-long~reads.once | long | yes | 0 | 28,103 | 200,324 | 4,979 | 12 | 0.182 |
| lean-long~trim.pointer | long | yes | 0 | 47,744 | 690,344 | 5,877 | 19 | 0.319 |
| bare | resume 1 + 2 | yes | 1 | 66,764 | 821,627 | 13,337 | 22 | 0.489 |
| lean-long | resume 1 + 2 | yes | 0 | 53,664 | 569,209 | 9,400 | 22 | 0.366 |
| lean-long~packet.state | resume 1 + 2 | yes | 0 | 52,935 | 687,759 | 10,234 | 26 | 0.383 |

*turns of the bare long row after compaction only.

`--rent` reads: removing reads.once or trim.pointer made the long run cheaper (-0.196, -0.059), removing
tools.lean cost +0.015, removing packet.state -0.001 and +0.018 over its two phases. Nothing shows a receipt for
any piece on this task; the long-task lean-long row ($0.545) was dearer than the $0.211 of the earlier run of the
same arm, so one-run differences of this size are variance, not evidence. All arms right. Bare vs lean-long on
resume: lean-long 25% cheaper, one run each. Not cut yet: needs more runs per arm.
