type: results ticket
status: written 2026-11-28 by the cloud session 012R3Cn (branch w-longtask); long task built, pilot run, six fable rows; no receipt
ticket: 26, the long task (ticket 19 "Wave 1 still owed", the two tasks; ticket 18 "How a stackable is proven", 4)

# The long task: results

## Goal anchor

Max's words, verbatim: "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers
still right, proven 5 v 5."

## What was built, and what was already there

| Step (brief) | State | Where | Proof |
|---|---|---|---|
| 1. follow-up turns in one session | ALREADY IN MASTER (commit deae4365, "same-session late questions"). Not rebuilt. `exam()` takes `then`: each late question is a `--resume` turn of the same session, one usage row a turn, graded at once by its `key` and `pick` | `workshop/bench/benchGHM.py` `exam()` | `exam_selftest` (fake ask: the late turns reach the session the work kept, each graded) passes |
| 2. partial credit | NEW. A grade whose last stdout line is `CHECKS <passed>/<of>` gives its own count. Each row of that question carries `grade_passed` and `grade_of`. RIGHT/WRONG is still the exit code | `grade_checks()`, `checks_selftest()`, `exam()` | `checks_selftest`: 7 of 9 read, no line / `CHECKS 3/9` with noise / `10/9` / `0/0` / empty counted nothing; rows carry 7 and 9 for the counted question and nothing for the plain one. Mutations, in a scratch copy: (1) no upper bound on passed, (2) first line instead of last, (3) rows drop the counts. All three FAIL the selftest; the unmodified copy passes |
| 3. the long sheet | BUILT ON REAL FILES. The sheet `long-task/long-cloud-exam.toml` (existed; rebuilt for the repo as it is now): turn 1 is the wide task's four changes in four big files; nine later turns (three builds, six questions about files read in turn 1 and about its own work); then a `resume` (a fresh session, the /clear) that does a fifth change in `loadout/usageGHM.py` | `long-task/` | keeper: `--keep` KEEP OK, 0 faults (untouched repo WRONG, reference applied RIGHT) |
| 3a. the grade | NEW `long-task/hidden_test_long.py`: six parts (rent_csv, checkup --only, presetGHM where, seed --dry-run, cold_rewrites, the whole selftest suite), prints `CHECKS n/6`. `hidden_test_more.py` now prints `CHECKS` too | `long-task/` | run on the untouched base: `CHECKS 0/6` (exit 1). On the fully patched state: `CHECKS 6/6` |
| 3b. references | REGENERATED on the current repo. `read-task/reference/wide-four.patch` no longer applied (the repo moved since 2026-11-24): regenerated with `patch -F3` and a fresh `git diff`, applies with `-C1`. `long-task/reference/long-more.patch` regenerated on top of it; `long-task/reference/long-resume.patch` new | `reference/` | applied in order on the base: all three apply |
| 3c. two late keys were broken | `late-presets` globbed the top of `loadout/presets/`, where no preset is any more (they moved to `use/` and `experiments/`), so its truth was a fixed 0. Fixed to `rglob` (truth 163). `late-where` matched two files once the first change landed (`presetGHM.py` defines `where` too), so the key printed two paths and could never pass. Scoped to `loadout/presets/` (truth `loadout/presets/presetGHM.py`) | sheet | each late key run on the repo: non-trivial truths |

Not fixed: `read-task/hidden_test_wide.py` globs `loadout/presets/*.json` at the top and finds nothing, so the wide
grade cannot pass on this repo whatever the session does. It is the read-task sheets' grade, not this ticket's.
The new grade uses `rglob`. The wide sheet's own keeper is also still stale until someone decides that.

## Pilot (step 4): one bare run on haiku, $0.125

Label `long-cloud-exam.toml 41c490ca1cc6`, arm bare, 11 usage rows. Transcripts in `/tmp/exam-transcripts/`:
work `20261128-141129-long-cloud.jsonl` (session c46184c0), late turns `20261128-141334` to `141631`, and the resume
`20261128-141631-long-cloud.jsonl` (session b620cb35, a new session: the /clear).

- Compacted more than once: YES. Work phases had 2 + 1 + 1 = 4 compaction events (2 in the first turn's file).
- Late questions in the same session: YES. Every late turn ran `--resume` on c46184c0.
- Resume phase ran: YES, its own session, row 11 present.
- All rows present: YES, 11 of 11.
- Grade: work 6/6 and each late build 1/1, so `grade_passed 9 / grade_of 9`. Verdict WRONG only because haiku
  answered `late-stacks` with "6" while listing seven names (the key's truth is 7). That is the model's miss, not
  the key's.

No fix was needed, so no rerun.

## Fable runs (step 5), model name `fable`

`claude --help` takes `--model fable` as an alias for the latest model; the rows record it as `claude-fable-5-2`
(the name in `budget.bill`'s price file). Cost is the sum of each run's `cost_list_usd`. Pre-run estimate from the
pilot's tokens and `prices.json`: $7.23 for a bare run, and the pilot's own list cost reproduced exactly ($0.125).

| # | Arm | Verdict | Grade (CHECKS) | Compactions (work phases) | Cost $ | Transcript (work phase) |
|---|---|---|---|---|---|---|
| 1 | bare | RIGHT, 11 of 11 rows | 9/9 | 5 | 7.328 | `20261128-142751-long-cloud.jsonl` |
| 2 | lean-long | RIGHT, 11 of 11 | 9/9 | 3 | 6.447 | `20261128-144919-long-cloud.jsonl` |
| 3 | bare | RIGHT, 11 of 11 | 9/9 | 5 | 7.118 | `20261128-151318-long-cloud.jsonl` |
| 4 | lean-long | RIGHT, 11 of 11 | 9/9 | 3 | 5.745 | `20261128-153006-long-cloud.jsonl` |
| 5 | bare | RIGHT, 11 of 11 | 9/9 | 4 | 5.927 | `20261128-154928-long-cloud.jsonl` |
| 6 | lean-long | RIGHT, 11 of 11 | 9/9 | 3 | 6.064 | `20261128-161153-long-cloud.jsonl` |

Per arm (three runs each): bare mean $6.791 (range 5.927 to 7.328); lean-long mean $6.085 (range 5.745 to 6.447).
Lean-long is 10.4% cheaper on the mean. Its range is not below bare's, since 5.927 (bare) sits inside 5.745 to 6.447.
Measured spend, all runs: $38.755 list (haiku pilot $0.125 plus six fable runs $38.629). Cap $45. A seventh run at the
observed range ($5.7 to $7.3) would take the total to $44.5 to $46.1, too close to the cap, so the paid runs stopped here.

Leak check before any cost was read (rule 5): the grader and reference file names (`hidden_test_long`,
`hidden_test_more`, `hidden_test_wide`, `hidden_test_rent_csv`, `long-cloud-exam`, the patch names) appear in none of
the seven round transcripts. The word `reference/` shows in some, but only as text the session read from
`benchGHM.py`'s own docstring. No run saw an answer key.

## Results

- Quality: all six fable runs RIGHT, 9 of 9 checks each; the haiku pilot WRONG on one late question. No quality
  drop was seen on fable under lean-long. The grade is not discriminating on fable (see weakest point).
- Cost: lean-long saves 10.4% on the mean of three runs a side. That is a LEAD, not a receipt: the ranges overlap,
  and the rule (`--rent`: every run without the piece costs more than every run with it) is not met.

## What is a result, what is a lead

- RESULT (mechanics): the long task runs as designed on fable and haiku. Several compactions, late questions in
  one session, a /clear and a resume that finishes a change, every row written, grade and keeper proven.
- RESULT (keeper): the long sheet's grade fails the untouched repo (CHECKS 0/6) and passes the reference (6/6).
- LEAD (cost): lean-long on fable: 10.4% lower mean cost over three runs a side, ranges overlapping. Not a receipt.
- NOT A RESULT (the 50% goal): no run comes near 50%. Nothing here measures a saving above 10%.

## Single weakest point

The task is too easy for fable. Six of six runs get all nine checks, so the grade cannot tell a good answer from a
worse one, and a cut in tokens cannot be shown to keep the answers right. The grade has no headroom on fable.

## Next decider

Make the task harder until bare fails some of the time (about 3 in 10 by the ticket 19 headroom rule), without
making it unfair. Then run three a side on fable again, and check the rent verdict.

## What no row measures (ticket 17)

Latency per answer, the quality of the answer wording, and any cost on other models beyond the three named here.
Not measured: a compaction-window sweep, and whether the /clear resume costs more than staying in one session.

## 5 v 5 (2026-11-28, added by the integrating session)

Two more runs a side, same commit (efa48870), same sheet label `41c490ca1cc6`, model `fable`, `--arm bare` and `--arm lean-long`.
Every figure below is summed from this worktree's rows in `workshop/bench/usage.txt` (11 rows a run).

| Side | List dollars, five runs | Mean | Tokens (in + out + cache read + cache write), five runs | Mean | Right |
|---|---|---|---|---|---|
| bare | 5.93, 7.03, 7.12, 7.33, 7.56 | 6.99 | 3,586,086; 3,788,429; 3,840,838; 4,000,104; 4,278,172 | 3,898,726 | 5 of 5 |
| lean-long | 5.75, 5.87, 6.06, 6.31, 6.45 | 6.09 | 2,683,919; 2,759,303; 2,836,476; 3,095,841; 3,344,915 | 2,944,091 | 5 of 5 |

- Tokens: every bare run is above every lean-long run (lowest bare 3,586,086, highest lean-long 3,344,915). By the receipt rule that is a RECEIPT, 5 v 5: -24.5% of tokens. Most of these tokens are cache reads, the cheapest kind.
- List dollars: -12.9% in the mean, and NOT a receipt: the bare run at 5.93 is under three lean-long runs (22 of 25 pairs have bare dearer).
- The goal anchor asks for more than 50%. Neither figure reaches it.
- Not usable, not counted: two runs made without `--arm` (22:19 and 22:57 in `exams.txt`, $6.11 and $6.71). Without the flag the exam runs in the repo folder itself and writes no usage rows, so they are not the bare arm. $12.82 spent for nothing; the integrator's mistake.
- Not verified: quality headroom (all ten runs are at the ceiling, ticket 35); the first six runs and the last four are about seven hours apart.

## Re-check, 2026-11-30

This ticket was written on 2026-11-28 against the master of that day. The work was then ported onto a master that had changed a great deal (206 pieces against 128, other presets, a longer usage file). A second pass re-ran the free commands behind this ticket's claims on the ported branch, and a skeptic re-ran each mismatch before it was kept. Where a line below and the text above disagree, the line below is the later reading. Unless a line says FIXED, nothing above was edited.

- Claim: Fix 3c: late-where is 'Scoped to loadout/presets/ (truth loadout/presets/presetGHM.py)' so it prints one path and can pass
  Later reading: The sheet's late-where key is not scoped to the presets folder: the port kept master's key, which leaves out two named files and prints every file that defines `where`. The 'Scoped to' wording in fix 3c describes the 2026-11-28 sheet, not this one. Keeper on 2026-11-30: KEEP OK.
- Claim: Not fixed: read-task/hidden_test_wide.py globs loadout/presets/*.json at the top and finds nothing
  Later reading: Replace the 'Not fixed' paragraph with: 'Fixed later on 2026-11-28 in 0b411e6e: read-task/hidden_test_wide.py now uses rglob (line 41), so its top-level glob is gone. The wide sheet's keeper has not been re-run.'

