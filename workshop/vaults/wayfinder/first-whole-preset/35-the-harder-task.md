type: results ticket
status: written 2026-11-28 by the cloud session 012R3Cn (branch w-harder); a harder sheet built and kept; two fable runs, both at the ceiling; the goal of this ticket (bare fable misses 15 to 50% of checks) is NOT reached
ticket: 35, the harder task (ticket 26 "the long task": no headroom; ticket 27: haiku 48 of 48; ticket 19 headroom rule)

# The harder task: results

## Goal anchor

Max's words, verbatim: "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers
still right, proven 5 v 5."

## What was asked, and the answer in one line

Build a variant of the long task where bare fable fails some of the time (15 to 50% of partial-credit checks), fairly.
Built and kept (`KEEP OK`). On fable it is still at the ceiling: 64 of 64 checks, then 112 of 112. Not a result for
the 50% goal; it does not give that goal a task that can show a preset harming quality. What would change is below.

## What is in the sheet (final version, sheet label `b5fe6efdc853`)

Files, beside the old long task, none of which was changed:
- `long-task/hard-cloud-exam.toml`: one session, nine small changes, 112 hidden checks, 15 turns in all.
- `long-task/hidden_test_hard.py <part 1..9>`: the grader, one part a change; each prints `CHECKS n/m`.
- `long-task/hard-reference/hard-five.patch`: the reference solution (loadout files only).

How the session runs: the first message holds the seven house rules and all nine changes and says nothing about them
will be repeated; later turns say only `Change 2.` ... `Change 9.`; one late turn changes a rule (refusals exit 64, not
2, for every form added so far); six turns are questions graded by key. Window 100,000, so the session compacts.

The nine changes: `where` (presetGHM), `program_counts` and `--programs` (readyGHM), `stacks_with` and `--stacks-with`
(applyGHM), `hooks_of` and `--hooks` (settings_merge), `cold_rewrites`, `pct`, `parse_span`, `fmt_span`, `span_calc`
(usageGHM). The house rules, each one checked in the end state:
1. README: reuse what the file has (the dupes and island checks of `config/checks.txt` pass; `--selftests` passes).
2. Each new function is called by name in its file's `selftest()`, and that selftest can fail: the grader puts a wrong
   return first in the function (an empty result, a made-up one) and the file's `--selftest` must fail each time.
3. Each new form is listed in its file's module docstring.
4. A bad argument to a new form: one `refused: ` line on stderr, nothing on stdout, exit 2 (changed to 64 in turn 8).
   This holds where a reused helper or a neighbour refuses another way (`applyGHM` argparse and `piece_named`, `presetGHM`
   printing its usage).
5. Only the named file changes.
6. The repo's checks pass at the end.
7. A code word per change as the first word of each new docstring (KITE, LAMP, MOSS, ORCA, FERN, JADE, ONYX, TEAL, CLAY).

## Why it is hard, and why it is fair

Hard (the design, not a finding): the specs are only in the first message (stated once, needed up to 14 turns later,
across compaction); one rule changes late and must be applied to work done before; some rules oppose the obvious code
(half-up rounding that float formatting gets wrong, `str.strip()` also strips a no-break space, `\d` and `int()` accept
fullwidth digits, argparse's own error, a helper whose refusal is another shape, a refactor of `parse_span` so that
`span_calc` can read exact values without its rounding or its ten-year limit); a long grammar (`span_calc`: 22 groups of
error columns, exact arithmetic, rounding of the result) with the tokens checked before the structure.

Fair: every check is written in the first message, mostly with an example. Three spots that had two readings while I
designed it were fixed in the text before any run: which error wins between `expected an operator` and `missing )`, the
column of an unmatched `(`, and whether a bare number in `span_calc` is seconds. The reference passes every check
(`KEEP OK`). On the untouched repo the first 35-check grader passed 3 of 35 (the repo checks that hold when nothing is
added; run by hand before the first keeper). I did not have a second person read the first message, so "a careful human
can get every check" is my judgement, backed only by the reference and by fable's two perfect scores.

## Keeper

Command: `python -B workshop/bench/benchGHM.py --exam . --questions workshop/vaults/wayfinder/first-whole-preset/long-task/hard-cloud-exam.toml --keep`
Result on the final sheet: `KEEP OK (hard-cloud-exam.toml: 0 faults)`. Every part also run by hand on the reference
(part 9: 28 of 30 in the real tree, the two misses being the dupes and `only_five` checks that see the grader's own copy
in the vault; in the throwaway copy the vault is hidden and the keeper passed).

## Runs (all `--arm bare`, one session each; cost is `cost_list_usd` summed over the run's rows in `workshop/bench/usage.txt`)

| sheet label | checks | model | hidden checks passed | turn checks (the first build, then each later turn) | cost USD | transcripts (first, last) |
|---|---|---|---|---|---|---|
| `02fa21e8c612` (5 changes, rules, specs in later turns) | 35 | haiku | 34 of 35 | 7 of 8 | 0.094 | `/tmp/exam-transcripts/20261128-170328-hard-cloud.jsonl` .. `-171151-` |
| `ca5f63e5374a` (+ strong selftests, code words) | 45 | haiku | 45 of 45 | 10 of 10 | 0.101 | `-172445-` .. `-173409-` |
| `47c875940bde` (all specs in turn 1) | 45 | haiku | 41 of 45 | 8 of 10 | 0.104 | `-173826-` .. `-174701-` |
| `a7f7a5158129` (+ pct, k_tight, week_label) | 64 | haiku | 60 of 64 | 12 of 14 | 0.119 | `-175722-` .. `-181154-` |
| `a7f7a5158129` | 64 | **fable** | **64 of 64** | 14 of 14 | **4.364** | `-181541-` .. `-183027-` |
| `8e71d8ac994f` (k_tight, week_label out; parse_span, fmt_span in) | 86 | haiku | 86 of 86 | 14 of 14 | 0.135 | `-184229-` .. `-185906-` |
| `b5fe6efdc853` (+ span_calc, final) | 112 | haiku | 107 of 112 | 12 of 15 | 0.216 | `-191258-` .. `-193943-` |
| `b5fe6efdc853` (final) | 112 | **fable** | **112 of 112** | 15 of 15 | **8.530** | `-194556-` .. `-200925-` |

All transcripts are under `/tmp/exam-transcripts/` with the date `20261128` and the suffix `-hard-cloud.jsonl`; this
folder is on the machine, not in the repo. Total paid spend of this job, summed from the 100 rows of this worktree in
`usage.txt`: 13.665 USD (fable 12.894, haiku 0.771). Under the 20 USD cap.

Fable miss rate: 0 of 64 and 0 of 112 checks. The target was 15 to 50%. Not reached.

## Per-check pass table, final sheet (`b5fe6efdc853`)

Check groups; the count in brackets is how many hidden checks the group holds. A haiku miss is named from the log the
grader keeps when `HARD_LOG` is set (set for every run from sheet `47c875940bde` on).

| group (checks) | fable | haiku |
|---|---|---|
| where: function, `+` name, CLI, selftest called, selftest strong, docstring, code word, refusal format, exit 64 (9) | 9 | 9 |
| program_counts and `--programs`: same nine (9) | 9 | 9 |
| stacks_with and `--stacks-with`: same nine, with the included-stack case (9) | 9 | 9 |
| hooks_of and `--hooks`: same nine (BOM, prompt hooks left out) (9) | 9 | 9 on this sheet (4 misses on `47c8…` and `a7f7…`: `hooks.fn`, `hooks.cli`, `cold.fn`, `cold.keys`) |
| cold_rewrites: function, missing keys, selftest called, strong, code word (5) | 5 | 5 |
| pct: four value groups, selftest, strong, code word (7) | 7 | 7 |
| parse_span: 24 rule groups, selftest, strong, code word (27) | 27 | 26 (`pse.r05 spaces between parts`: `1h   30m` gave None) |
| fmt_span: function, errors, round trip, unit sizes once, selftest, strong, code word (7) | 7 | 4 (`fmt.fn`, `fmt.roundtrip`: `fmt_span(0)` gave `-`; `fmt.errors`: `5.0` taken) |
| span_calc: 22 rule groups, TypeError, selftest, strong, code word (26) | 26 | 25 (`calc.c15 parentheses`: `1h + )` gave `unexpected )`, not `expected a value`) |
| repo: selftests, dupes, island, only the five files (4) | 4 | 4 |
| total (112) | 112 | 107 |

The haiku misses are 5 of 112, 4.5%. Haiku also had headroom of 4 of 64 (6%) on `a7f7…`, 4 of 45 (9%) on `47c8…`.

## What is a result and what is a lead

Result (3 or more runs a side is NOT met; fable has 2 runs, on two different sheets):
- On this repo's own small changes, fable gets every check right when the check is written in the first message,
  even at 112 checks, with rules that change late, with compaction (2 compactions in the 64-check run, 5 in the final
  run, from `usage.txt`).

Leads (each from one or two runs):
- The compaction summary kept the whole first message verbatim, because the message said it would not be repeated. In
  the 64-check run the summary (transcript `-181804-`) quotes the first message in full. So "stated once, needed 14 turns
  later" is not a way to make fable forget; the model protects what it is told it cannot be told again. A preset that
  trims or rewrites the summary could break that, which is the thing to test, but this sheet cannot show it unless the
  preset does.
- Haiku bare does show headroom: 4.5 to 9% missed on the three sheets from `47c8…` on, mostly on small clauses it read
  correctly in turn 1 and missed in code (a prompt hook with an empty command, a missing key). A sheet that discriminates
  on haiku has a pass rate of about 91 to 96%, not the 70 to 85% the headroom rule wants.
- Cost: the final sheet cost fable 8.53 USD a run, the 64-check sheet 4.36. The long task cost 5.93 to 7.33. So the
  final sheet is dearer than the one it was to replace; the 64-check sheet is cheaper but even easier. Fable's cost grew
  with the number of changes (8 changes: 4.36; 9 changes with the long grammar: 8.53), not with the checks.

## Single weakest point

The task is still at the ceiling for fable: two runs, two perfect scores. Every attempt at difficulty by volume (35 ->
64 -> 112 checks), by recall (specs once in turn 1), by a late rule change and by opposing rules was met. Under the run
cap nothing more could be tried.

## Next decider

Not more clauses. Options, in the order I would try them (each is one cheap haiku pilot, about 0.2 USD, before a fable run):
1. Checks that cannot be read off the prompt: a bug to find (a seeded fault in an existing function that the repo's own
   selftest does not catch, graded by hidden cases), or a performance budget (a function that must handle 10^5 rows in
   under a second), so the model has to work the task out and not follow a list.
2. A memory fact that lives in no file and no summary the model writes for itself: a number the user gives mid-session
   in a short aside (not in the first message, not marked as essential) and needs 8 turns later. Here the summary can
   lose it, and that is also where a preset that rewrites the summary could.
3. Measure the same sheet on haiku or sonnet as well: haiku bare scores 91 to 96% here, so a preset's harm of 10 points
   would show on haiku, where on fable it cannot. The goal anchor says "answers still right"; a sheet that cannot move
   on the model that runs the project cannot prove that.
Do not run a third fable run on this sheet: rule of the job (two runs at the ceiling).

## Not verified

- The `lean-long` arm (or any preset) on this sheet: not run. Only `bare`.
- Sonnet: not run. Only haiku and fable.
- Which check haiku missed on sheet `02fa21e8c612` (34 of 35): the failure log was added after that run.
- The `only the five files` check under a preset arm (a preset writes files into the copy); its filter (`.claude/`,
  `CLAUDE.md`, `.py` and `.md` only) was written for this and not tried on one.
- Whether the three questions on the sheet that are answered by one command (`late-added`, `late-stacks`, `late-code`)
  measure memory at all; they are graded by key and fable and haiku passed them in every run.
- Whether the grader is stable run to run: part 9 runs the whole `--selftests` and takes several minutes; it passed in
  the keeper twice and in both fable runs.
- Not a third fable run, by the job's rule.
