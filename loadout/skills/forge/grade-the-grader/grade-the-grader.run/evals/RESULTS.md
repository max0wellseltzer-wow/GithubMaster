# grade-the-grader-run: test results

Method: each case runs twice, `with_skill` (reads this SKILL.md) and `without_skill`, each as a separate
headless `claude -p` session (haiku, slash commands off, own work dir). Each run gets the case's graders,
baseline and reference answers and must classify every assertion. Graded inline by one grader against the
case's graders/. Workspace (scratch, not committed): scratch/skill-evals/grade-the-grader-run/iteration-1.

## Cases
- run-mixed-boxes: four assertions, one per box (KEEPS, BLIND, BROKEN, BACKWARDS). Expected: not USELESS, TOTAL 1 of 4.
- run-useless: two assertions, both BLIND. Expected: USELESS, not trustworthy.
- run-blind-heavy: three BLIND, one KEEPS. Expected: BLIND above a quarter, so not trustworthy.

## Iteration 1 (SKILL.md unchanged)
| case | with_skill | without_skill |
|---|---|---|
| run-mixed-boxes | 6/6 | 4/6 |
| run-useless | 3/3 | 3/3 |
| run-blind-heavy | 4/4 | 2/4 |
| total | 13/13 = 1.00 | 9/13 = 0.69 |

Mean tokens per run (cache reads included): 237,953 with_skill, 204,256 without_skill.

Verdict (verdict.py iteration-1): `VERDICT: TIE (p=0.500 > 0.05)`, 2 won / 0 lost / 1 tied. Three cases cannot
reach p<=0.05, so this is a TIE by construction.

## What the without_skill runs got wrong
- run-mixed-boxes: headline "Case verdict: USELESS" although 01 is KEEPS (the rule says not USELESS). No TOTAL line.
- run-blind-heavy: called USELESS; the BLIND share (75 percent, above a quarter) is not given as the reason;
  no stricter rewrites.
- with_skill followed the report shape (CASE line, TOTAL line, trustworthy yes or no) in all three cases.

Changes: none. Iteration 2 not run (no failed case traced to the skill text).

## Checks run
- quick_validate on this folder: valid.
- skillsGHM check: ok (261 skills).

## Limits
- One grader (inline). The grader also read each case's expectations, so grading can be biased.
- Non-bare sessions (bare mode has no auth here); global settings and CLAUDE.md still loaded for both arms.
- The stricter-rewrite expectation for run-blind-heavy was judged from the text: 01 and 03 got rewrites, 02 was
  proposed for deletion. Counted as passed.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals forge/grade-the-grader/grade-the-grader.run --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| run-blind-heavy | 3/4 | 1/4 | yes |
| run-mixed-boxes | 0/6 | 3/6 | yes |
| run-useless | 0/3 | 2/3 | yes |

Verdict (2026-12-13): TOO FEW (3 cases; 6 needed for a verdict): 1 won / 2 lost / 0 tied.
