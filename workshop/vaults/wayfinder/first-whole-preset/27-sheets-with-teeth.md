# 27: sheets with teeth

Goal anchor (Max's, verbatim): "Cut a long multi-session project's billed tokens by more than 50% against bare, with
answers still right, proven 5 v 5."

Why this ticket: TESTS.md [headroom] says no sheet in the vault has room for a sonnet arm to lose, and [next] asks
for one. The paired test (`benchGHM.py --paired`) cannot call a WIN with fewer than 6 questions that part the arms,
and the vault sheets have 1 to 5 questions.

## Results

| Item | State | Number |
|---|---|---|
| 1. `workshop/bench/sheetsGHM.py`: a question sheet for any repo | done | GithubMaster sheet: 48 questions, 13 kinds, label `sheets-githubmaster.toml d3c94d3ef0e5`. Selftest 10 of 10 ok. Three scratch mutations each fail the selftest (listed below) |
| 2. `workshop/bench/powerGHM.py`: questions a proof needs | done | 90% against 75%: 111 questions (independent), 100 (shared difficulty). 90% against 60% with 48 questions: power 0.90 |
| 3. calibration, bare haiku, the GithubMaster sheet | done | 48 of 48 right, $0.19, 431 s. Zero wrong |
| 3b. sonnet on the kinds haiku failed | not done | no kind was failed by haiku on the final sheet |
| brain sheet (`/home/user/brain`) | partly: a 36-question sheet exists (below 40), not committed; the 40-question run was still going at commit | scratchpad, see "Files" |

Paid spend: $1.02 of the $10 cap (three haiku runs of 48 questions, $0.18 to $0.19 each; one sonnet run of 7
questions, $0.46 of the $4 sonnet cap). Every run is a row in `workshop/bench/usage.txt`; the labels are in the
table below.

Calibration rows, all bare, all on the same questions:

| Sheet label | Model | Right | Cost | What changed |
|---|---|---|---|---|
| `6dbc47775979` | haiku | 45 of 48 | $0.18 | first copy: validation copies kept `.claude`, so a selftest key answered differently in the graded copy (selftest_last-39) |
| `e676966fea32` | haiku | 46 of 48 | $0.195 | selftest keys run in a fresh extraction of the commit; `class_file-41` and `preset_holds-25` right this time |
| `d3698852804d` | sonnet | 6 of 7 | $0.46 | 7 count questions of the `e676966fea32` family; `call_count-29` wrong (said 4, truth 3) |
| `d3c94d3ef0e5` | haiku | 48 of 48 | $0.19 | final: `stack_size` only on folders named for stacks; `call_count` asks for calls in code |

## What is a result and what is a lead

Result:
- The generator's own checks. Each kept key gives the same answer in two fresh copies, and that answer equals the truth
  the generator computes in Python. Two copies are how the grade is made, so the check is the grade's own check.
- Power table (`powerGHM.py`, seed 27, 1,500 sheets a row, ALPHA 0.05). Hand case, checked in the selftest: 9 for A
  and 1 for B out of 10 parted questions is p = 22/1024 = 0.0215, a WIN; 8 and 2 is p = 112/1024 = 0.109, a TIE.
- Haiku bare: 48 of 48 right on `d3c94d3ef0e5`.

Lead (not a result):
- Haiku changed its verdicts between runs of the same questions: 45 of 48 and 46 of 48 on the earlier labels. One
  run each, so the run-to-run noise on this sheet is 1 to 3 questions, a lead.
- Sonnet missed `call_count-29` on an earlier label. Its wording allowed a count of text mentions; the final wording
  says "in code". Untested on sonnet.

## What the generator found wrong in itself (fixed before the commit)

1. Copies kept `.claude`, the bare arm's copy does not. Fixed: the validation copy removes `.claude`.
2. A selftest key ran in a copy the session had already used. Fixed: it runs from a fresh extraction of the copy's commit.
3. `stack_size` picked `config/allowed-new.txt` (a list of names, not a stack). Fixed: only folders named for stacks.
4. The first version was quadratic (a tree walk per name), 5+ minutes before it was stopped. Fixed with one index pass.

## Weakest point

The sheet is at the ceiling for haiku: 48 of 48. Its questions are answered by a single `ast` pass in the repo, and a
haiku session with tools finds them. A sheet at this level cannot show quality rise or fall for haiku, and the
power table says a 15-point difference needs 100 or more questions, so 48 questions can prove only gaps of about 25 to
30 points.

## Next decider

Max decides which kind of question to add, because only a kind that haiku fails can give headroom. Candidates, none
tested: a question whose answer joins two facts from different files (for example, which pieces are in both a preset
and a stack), or a kind that needs the session to act (the wide-resume task, ticket 23, is already at haiku 6 of 10).
If the answer is "no new kind", the cost of a proof is the power table's column: about 100 questions for a 15-point
gap, about $0.004 a question for haiku bare and 2 runs a question.

## Files

- `workshop/bench/sheetsGHM.py` (generator; `--selftest`; `--out`, `--seed`, `--count`, `--per-kind`, `--hide`)
- `workshop/bench/powerGHM.py` (power table; `--selftest`; `--usd`, `--trials`)
- `workshop/vaults/wayfinder/first-whole-preset/sheets-githubmaster.toml` (the frozen sheet, label `d3c94d3ef0e5`)
- brain sheet, not committed, not calibrated: `/tmp/claude-0/-home-user/c10f0e1d-6eb8-5aad-a9ce-16bd98cb684c/scratchpad/sheet-brain.toml`
  is the 36-question version (`--per-kind 4`, label `389ce9539a8a`, below the 40 minimum; the generator exits 1 for it).
  A `--per-kind 7` run for 40 or more was still running at commit (`scratchpad/gen-brain4.log`); its output is not in this ticket.
- `workshop/bench/usage.txt` and `workshop/bench/exams.txt`: the bench's own appended rows for the runs above

Mutations of the generator selftest, each run in a scratch copy outside the repo (all three fail it):
1. the two-copy determinism check removed (fails: random selftest dropped; a key that differs between copies is refused)
2. the check against the computed truth removed (fails: a key that disagrees with the truth is refused)
3. the seed ignored (fails: same seed, same bytes)

Stray: an untracked `--selftest/` folder (with `.claude/` and `.gitignore` inside) appeared in this worktree during the
runs. I did not create it on purpose and removed it.

## Not verified

- No sonnet run on the final sheet. Its only sonnet row is the earlier label's seven questions.
- The power table assumes one run an arm a question, and two models of how questions differ. The real parted share of a
  pair has not been measured.
- The keys read the repo as it is at grading time: an edit that changes an answer changes the sheet's truth. A sheet is
  valid for one commit of the repo.
- The brain sheet is not calibrated and not committed.

## Re-check, 2026-11-30

This ticket was written on 2026-11-28 against the master of that day. The work was then ported onto a master that had changed a great deal (206 pieces against 128, other presets, a longer usage file). A second pass re-ran the free commands behind this ticket's claims on the ported branch, and a skeptic re-ran each mismatch before it was kept. Where a line below and the text above disagree, the line below is the later reading. Unless a line says FIXED, nothing above was edited.

- Claim: TESTS.md [headroom] says no sheet in the vault has room for a sonnet arm to lose, and [next] asks for one (line 6)
  Later reading: Line 6: say the claim is as of the 2026-11-28 ticket, e.g. 'TESTS.md [headroom] said (at writing) that no sheet has room for a sonnet arm to lose, and [next] asked for one. Both have since changed: [headroom] is now a Nov 27 wide-resume haiku result, and [next] is about ticket 23.'


- 2026-12-13: the sheet was written again by `sheetsGHM.py --reformat` (each key on many lines, so no line is
  over 2000 characters; every value parses the same). Label `d3c94d3ef0e5` is now `c54cb7f79dfd`: same questions,
  same keys; rows in usage.txt under the old label are the same sheet.
