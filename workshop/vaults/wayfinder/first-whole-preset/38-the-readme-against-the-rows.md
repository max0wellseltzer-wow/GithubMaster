type: results ticket
status: written 2026-12-04 by the cloud session 012R3Cnd (worktree f-readme, branch f-readme); tool built, run once on the real README; README not changed; paid runs none ($0); revised 2026-12-04 after a second reader (section at the end)
ticket: 38, the README's figures against the bench rows (ticket 30 found them by hand)

# The README against the rows

## Goal anchor

Max's words, verbatim: "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers
still right, proven 5 v 5."

## Counts

`python -B workshop/bench/readmeGHM.py` (README.md and workshop/bench/usage.txt at commit 4aa7bbe4):

**8 claims: MATCH 2, DIFFERS 0, CANNOT 6.** Receipt rule (3 or more runs a side, every run of the other arm dearer
than every run of the preset) met by the one fitting candidate: 1 claim (lean-short -52% vs bare).
The four CANNOT figures of lines 175-176 come from the research folder, not usage.txt; checked there by hand, by
median, all four agree with README within 0.5 points (section below).

## What was built

`workshop/bench/readmeGHM.py`. It reads README.md, takes every table with a `Preset` column, pulls each percent in a
row's last cell with the preset, the other arm, model, task words, run count and date its words name, finds the
usage.txt rows that fit, groups them into runs (`x22GHM.runs_of`, by import through `receiptsGHM.load_sibling`),
recomputes the figure from each side's median run cost (`x22GHM.run_cost`) and prints MATCH (within 2 points),
DIFFERS or CANNOT (with the reason, and every candidate with its figure when several fit). Void sheets
(`receiptsGHM.void_reason`) are never candidates. A dated claim keeps each side to that day's rows when it has any.
When README states a run count and the other arm has more runs, a note also gives the figure from the other arm's
runs interleaved with the preset's (the same sitting). It writes nothing and never edits README. `--markdown` prints
the table below.

Selftest (`python -B workshop/bench/readmeGHM.py --selftest`, 23 checks, ALL OK): a built README and usage file with a
MATCH, a DIFFERS, a CANNOT where two sheet labels of one task fit, a CANNOT with no rows, a claim with no arm of its
own, a clause on another model, a void sheet, runs of three phase rows, a 2-point MATCH and a 3-point DIFFERS,
exactly touching ranges, 2 v 2 runs, a claim left one candidate by elimination, a parent-preset arm, rows with no cost,
'2/3 right', no task named with two sheets, and pooled rows that differ while the interleaved runs give README's
figure; and the README hashed before and after. First round of mutations (the first commit), each made the selftest
exit 1: (1) tolerance `<= TOLERANCE` to `<= -1`; (2) a claim's "against X" carried to the next claim; (3) void sheets
kept; (4) the date filter dropped; (5) the stop at a clause on another model dropped. Second round, 14 mutations run
by a script in a scratch copy, every one exit 1: one row a run, tolerance 8, receipt `<` to `<=`, the 3-runs-a-side
condition dropped, parent dropped from the arms, RUNS reading the numerator, the elimination guard removed, the
no-cost filter removed, the tasks condition dropped from "several sheets fit", the model filter dropped, median to
mean, the interleave pad 0, the date filter dropped, void sheets kept.

## Results table

`python -B workshop/bench/readmeGHM.py --markdown`, verbatim:

| line | preset | README says | vs | model; task; runs; date | verdict | rows say (each candidate) | receipt rule |
|---|---|---|---|---|---|---|---|
| 174 | lean-short | -52% | bare | sonnet; wide; 3; 2026-11-28 | MATCH | note: README says 3 runs; rows have 3 v 12; the 3 bare runs interleaved with the preset's (19:45-20:41) give -52% (right 3/3, median $0.5804; receipt rule met)<br>wide-exam.toml c8fc1f123a30, sonnet, vs bare: -51% (3 v 12 runs, right 3/3 v 7/12, median $0.2777 v $0.5652; 2026-11-28 / 2026-11-28; receipt rule met) | meets |
| 174 | lean-short | -16% | lean-long | sonnet; wide; 3; 2026-11-28 | MATCH | note: README says 3 runs; rows have 3 v 11; the 3 lean-long runs interleaved with the preset's (19:52-20:47) give -16% (right 3/3, median $0.3308; receipt rule not met)<br>wide-exam.toml c8fc1f123a30, sonnet, vs lean-long: -18% (3 v 11 runs, right 3/3 v 6/11, median $0.2777 v $0.3405; 2026-11-28 / 2026-11-28; receipt rule not met) | fails |
| 175 | lean-skeleton | -52% | lean-long | haiku; recall; 15; 2026-11-28 | CANNOT | note: no rows: lean-skeleton and lean-long share no sheet and model among recall | no rows |
| 175 | lean-skeleton | -56% | lean-long | sonnet; ?; 4; 2026-11-28 | CANNOT | note: no sheet named; no rows: lean-skeleton and lean-long share no sheet and model | no rows |
| 176 | lean-bone | -56% | (not named) | haiku; recall; ?; 2026-11-28 | CANNOT | note: no arm named<br>recall-exam.toml a26603da0168, haiku, vs bare: -57% (25 v 25 runs, right 25/25 v 21/25, median $0.0027 v $0.0062; 2026-11-28 / 2026-11-28; receipt rule met)<br>recall-exam.toml a26603da0168, haiku, vs lean-long: -20% (25 v 15 runs, right 25/25 v 13/15, median $0.0027 v $0.0034; 2026-11-28 / 2026-11-28; receipt rule not met) | met by recall-exam.toml a26603da0168/bare |
| 176 | lean-bone | -62% | (not named) | sonnet; ?; ?; 2026-11-28 | CANNOT | note: no arm named; no sheet named<br>headroom-exam.toml d0d6ea331103, sonnet, vs bare: -54% (2 v 2 runs, right 2/2 v 2/2, median $0.7000 v $1.5096; 2026-11-28 / 2026-11-28; receipt rule not met)<br>headroom-exam.toml d0d6ea331103, sonnet, vs lean-long: -19% (2 v 2 runs, right 2/2 v 2/2, median $0.7000 v $0.8617; 2026-11-28 / 2026-11-28; receipt rule not met)<br>long-cloud-exam.toml ba5f12855a66, sonnet, vs bare: -29% (3 v 3 runs, right 2/3 v 2/3, median $0.9016 v $1.2691; 2026-11-28 / 2026-11-28; receipt rule not met)<br>long-cloud-exam.toml ba5f12855a66, sonnet, vs lean-long: +6% (3 v 2 runs, right 2/3 v 2/2, median $0.9016 v $0.8545; 2026-11-28 / 2026-11-28; receipt rule not met)<br>wide-exam.toml c8fc1f123a30, sonnet, vs bare: -35% (3 v 12 runs, right 2/3 v 7/12, median $0.3648 v $0.5652; 2026-11-28 / 2026-11-28; receipt rule met)<br>wide-exam.toml c8fc1f123a30, sonnet, vs lean-long: +7% (3 v 11 runs, right 2/3 v 6/11, median $0.3648 v $0.3405; 2026-11-28 / 2026-11-28; receipt rule not met) | met by wide-exam.toml c8fc1f123a30/bare |
| 180 | lean-long | -29% | bare | ?; wide; 3; - | CANNOT | note: no model named; several sheets fit<br>wide-exam.toml 9447a9c52134, sonnet, vs bare: -28% (4 v 3 runs, right 4/4 v 3/3, median $0.3377 v $0.4702; all dates / all dates; receipt rule met)<br>wide-exam.toml c8fc1f123a30, haiku, vs bare: -26% (8 v 4 runs, right 2/8 v 3/4, median $0.0709 v $0.0961; all dates / all dates; receipt rule not met)<br>wide-exam.toml c8fc1f123a30, sonnet, vs bare: -36% (25 v 22 runs, right 17/25 v 14/22, median $0.3401 v $0.5348; all dates / all dates; receipt rule not met) | met by wide-exam.toml 9447a9c52134/bare |
| 180 | lead-helpers | -1% | (not named) | ?; wide; ?; - | CANNOT | note: no arm named; no model named; several sheets fit<br>wide-exam.toml 9447a9c52134, sonnet, vs bare: +0% (3 v 3 runs, right 3/3 v 3/3, median $0.4714 v $0.4702; all dates / all dates; receipt rule not met)<br>wide-exam.toml 9447a9c52134, sonnet, vs lean-long: +40% (3 v 4 runs, right 3/3 v 4/4, median $0.4714 v $0.3377; all dates / all dates; receipt rule not met)<br>wide-exam.toml c8fc1f123a30, sonnet, vs bare: -10% (3 v 22 runs, right 0/3 v 14/22, median $0.4787 v $0.5348; all dates / all dates; receipt rule not met)<br>wide-exam.toml c8fc1f123a30, sonnet, vs lean-long: +41% (3 v 25 runs, right 0/3 v 17/25, median $0.4787 v $0.3401; all dates / all dates; receipt rule not met) | met by none |

## Where the skeleton and bone figures come from (checked by hand, not by the tool)

The four figures of lines 175-176 were written in commit a07cca1d from `workshop/research/2026-11-25_stack-experiments/`
(run.py), not from usage.txt. Recomputed from that folder's `results.jsonl`, rows of 2026-11-28 only, against
`leanlong`, by a one-off command run in this session (not in the tool). MEDIAN is the figure, as the tool and the
rest of the bench use; the mean is shown only because the first version of this ticket used it by mistake:

| arm | model | runs | median vs leanlong | README | mean (not the figure) | every leanlong run dearer | receipt rule |
|---|---|---|---|---|---|---|---|
| skeletonp | haiku | 15 v 15 | -52.3% | -52% | -50.5% | no | fails |
| skeletonp | sonnet | 4 v 4 | -55.7% | -56% | -50.5% | no | fails |
| bonep | haiku | 15 v 15 | -55.8% | -56% | -57.5% | yes | meets |
| bonep | sonnet | 4 v 4 | -61.5% | -62% | -60.5% | yes | meets |

By median all four agree with README within 0.5 points. Note the research arms (`skeletonp`, `bonep`, `leanlong`) are
run.py's own arms, not the presets as `ghm` applies them.

## What is a result and what is a lead

Result (tool, real data, selftest that can fail):
- lean-short -52% vs bare, line 174: MATCH. README's "3 runs each, 9/9 right" reproduces exactly from the runs of
  the 19:45-20:55 sitting on wide-exam c8fc1f123a30, sonnet (after the hidden test was fixed, commit a07cca1d): bare
  $0.7814, $0.5804, $0.5769 (median $0.5804), lean-long $0.3666, $0.3308, $0.3184 (median $0.3308), lean-short
  $0.2687, $0.2777, $0.3952 (median $0.2777), all 9 RIGHT: -52% and -16%. Pooling the whole day (12 bare runs 7/12
  right, 11 lean-long runs 6/11, most WRONG runs from before the fix, 18:07-18:19, or from later sittings) gives -51%
  and -18%. The receipt rule holds against bare either way (every bare run dearer).
- lean-short -16% vs lean-long: MATCH, receipt rule NOT met (the ranges overlap: lean-long's $0.3184 is under
  lean-short's $0.3952). README does not say receipt.
- lean-skeleton and lean-bone, lines 175-176, against leanlong in the research folder: all four agree by median
  (table above); bone meets the receipt rule on both models, skeleton on neither.

Leads (one reading of ambiguous words, or another file):
- lean-bone "haiku recall -56%", line 176, names no arm. In usage.txt it is -57% against bare with a receipt, and -20%
  against lean-long. The row above says "against today's lean-long", and the research folder gives -55.8% against
  leanlong by median: that is the source, and it matches. The two sources disagree on what lean-long costs on recall
  relative to bone (usage.txt lean-long 13/15 right, median $0.0034).
- lean-long -29% on "the four-folder wide task" (line 180): `wide-exam.toml 9447a9c52134`, sonnet, is the label
  of ticket 24's round 1 (its line 45); there it is -28% with a receipt (lean-long 4 runs in the rows, 3 in ticket 24).
  Ticket 24 (lines 42-43) says the c8fc1f123a30 rows of its round 0 are all WRONG and must not be pooled; the tool
  cannot know that, which is also why lead-helpers shows 0/3 right there. The other sheet label gives -36% (sonnet) and -26% (haiku).
- lead-helpers "-1% there": on 9447a9c52134 sonnet against bare the rows give +0% (3 v 3). Within 2 points of -1%
  if bare is the arm meant.

## Proposed lines for the owner (README not changed)

- line 174: no change. Its figures and "3 runs each, 9/9 right" reproduce from the 19:45-20:55 sitting. Optional:
  name the sheet label (`wide-exam c8fc1f123a30`) so a reader does not pool the day's earlier WRONG runs.
- lines 175-176: keep the figures. Optional: add the source and run counts, for example
  `(workshop/research/2026-11-25_stack-experiments, run.py arms, medians; haiku 15 v 15 runs, sonnet 4 v 4; 2026-11-28)`
  and, for line 176, `against today's lean-long` so the bone figures name their arm.
- line 180: `-28% against bare on the four-folder wide task (wide-exam 9447a9c52134, sonnet, 4 v 3 runs, all right, every bare run dearer); lead-helpers measured +0% against bare there (3 v 3, ticket 24)`

## The weakest point

The reading of words. The tool parses the README's own phrasing with a few rules (an arm comes from "against X" in
the clause or a lead-in clause; a task word names a sheet only when it equals a sheet's file stem). "edit" names no
sheet, "recall" names five questions mixed into one median, and a claim with no arm is read against bare, lean-long and
the row's parent preset. A phrasing the rules do not know reads CANNOT rather than wrong, but a sentence that names
the right words for another meaning would be matched silently.

## The next decider

One rule for the README rows: each figure names its sheet label, model, other arm and run counts a side, in a fixed
form (`vs <arm>, <sheet label>, <model>, <n> v <m> runs`). Then this tool can give MATCH or DIFFERS on every line, and
it can join the gate as a check. Cost: one edit of README by its owner, no paid run.

## Not verified

- The bench sheets used for the skeleton and bone figures (run.py's own recall and rent-csv tasks) were not compared
  with usage.txt's recall-exam rows: the two may be different questions.
- Right counts the README states ("9/9 right", "3/3 right") are printed but not checked against the rows by the tool.
- Recall-exam medians mix five questions; neither side was balanced by question.
- Figures outside the preset table (for example `+22% cost` for lean-talk, line 186) are not read.

## Second reader

A skeptic reviewed the first commit (bf8be1a0). Each finding was reproduced with its own command before any change.
- The skeleton and bone figures were recomputed with means; README used medians. Reproduced: medians -52.3, -55.7,
  -55.8, -61.5 against README -52, -56, -56, -62. Fixed: the table above is by median, the "differs by about 5
  points" sentence and the proposed lines 175-176 are gone; README's figures stand.
- "3 runs each, 9/9 right" was called not what the rows hold. Reproduced: the 19:45-20:55 runs give $0.580, $0.331,
  $0.278, 9/9 RIGHT, -52% and -16%. Fixed: the ticket says so, the proposed line 174 is gone, the "which 3 bare runs"
  item left Not verified, and the tool now prints the interleaved runs' figure in its note (selftest checks it).
- The selftest never built a run of several rows. Reproduced: with one row a run the old selftest passed. Fixed: a
  phased preset (3 runs of 3 phase rows) asserts 3 runs and a $0.30 median run; the mutation now fails.
- Eight more mutations survived. Reproduced for the 3-runs-a-side one (old selftest exit 0). Fixed: a case for each
  (2-point MATCH and 3-point DIFFERS, exactly touching ranges, 2 v 2 runs, elimination, parent arm, no-cost rows,
  '2/3 right', no task with two sheets); all 14 mutations of the second round now exit 1.
