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

## Receipts from real sessions, 2026-11-23 (no session started, no token spent)

Every transcript in `~/.claude/projects` (1,675 files, 2026-10-04 to 2026-11-23), walked once. A transcript stores
each tool result as the model saw it, so a piece's own `reply()` can be given the stored result and asked what it
would have done. Bytes are exact. Byte-turns = bytes x the requests that came after in the same context. The walk
gave the 8 hand-worked answers of a made-up transcript; a second pass written apart from it and using no piece
agrees on requests (62,611 against 62,624) and cache reads (0.014% apart). Scripts and both result files:
`scratch/replay/` in the worktree of this commit (not committed).

| piece | on real sessions | reading |
|---|---|---|
| trim.pointer | would have cut 2,903 of 32,811 Bash results by 18,308,510 bytes: 24.7% of all Bash result bytes, 10.4% of all tool-result byte-turns | a receipt in bytes, measured on the 40+40-line code (the byte-budget rewrite on branch ghm/trim, 27ab44e, is not measured); how often a session then reads back what was cut is not measured |
| trim.pointer, PowerShell | 264 of 5,930 results, 1,646,807 bytes (19.9% of PowerShell result bytes) it did not cover | covered since this commit; not seen live |
| reads.once | 7 of 8,862 reads were the same file, range and bytes at 400 bytes or more: 9,459 bytes. 1,801 reads were of a file already read in that context, almost all by another range | no receipt, as in the bench (-0.196). Cut 2026-11-23 on Max's word ("Cut reads.once"): out of lean-long and out of `loadout/`; its last copy is in commit `3a45b46` |
| tools.lean, deny.tools | the 16 tools were called 64 times in 86,764 calls, in the project folders `C--Users-Max` (37), `C--Autotrade` (22) and `C--Autotrade-tv-screener` (5); never in a GithubMaster or autotrade.2 folder | safe there; a repo that schedules or publishes artifacts wants its lines back |
| cache.keep, packet.state | 196 requests after a session's first found no cache and rewrote 47,703,623 tokens, 13.4% of all cache writes; 116 of them came after 60 minutes or more idle (35,324,330 tokens, 304,520 each on average) | what a /clear with a state packet avoids; not measured as an arm |

Where the tokens went: 62,611 requests; cache reads 97.3% of all tokens, cache writes 2.3%, output 0.4%. The mean
prompt of a main-session request was 334,175 tokens; a session's first prompt, repeated on each of its requests, is
17.0% of main-session prompt tokens (31.0% for subagents), so most of what is read back is what a session gathered,
not what it started with. Subagents made 43.7% of the requests and 43.9% of the cache writes; 67.3% of their
requests ran on claude-opus-5-5 and 2.2% on claude-haiku-5-5. Tool results by byte-turns: Bash 53.4%, Read 29.0%,
PowerShell 6.1%. What the rest of a prompt is made of, bytes per token, and the same ledger weighed by price:
ticket 10.
