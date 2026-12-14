# skill-cost-listing: test results

Cases (skill-creator layout, in this folder): `listing-totals-per-skill`, `single-skill-target`.
Runs: headless `claude -p` (haiku), one sandbox per run (project and config outside the worktree), with and
without the skill. Workspace: `scratch/skill-evals/skill-cost-listing/` (gitignored).

| iteration | case | with skill | without skill |
|---|---|---|---|
| 1 | listing-totals-per-skill | 5/5 | 3/5 |
| 1 | single-skill-target | 3/4 | 0/4 |
| 2 | single-skill-target (after the cost.py fix) | 4/4 | 0/4 |

Pass rate (mean over cases): iteration 1, with 0.88, without 0.30. Iteration 2 (the one case rerun), with 1.00,
without 0.00.

Verdict (skill-verdict, `verdict.py`): iteration 1: TIE (2 cases; the sign test needs at least 6 cases to call
a WIN or LOSS). Iteration 2: TIE (1 case).

Tokens (sum of total_tokens over runs, input + output + cache): iteration 1 with 332,830, without 258,648.
Iteration 2 (single case): with 274,934, without 275,884. Per-run totals are in each run's `timing.json`.

The one with-skill miss in iteration 1 (single-skill case) was a strict-grader failure on wording. The same
case passed 4/4 in iteration 2, so the grader is sensitive to run-to-run variation. Per-run misses for the
without-skill arm are in the grader files; they were not re-checked item by item for this file.

## Changes

- `loadout/skills/forge/skill-cost/cost.py` (shared with skill-cost-full): `measure()` now reports a body over
  the 8,192 byte cap as a FAULT line. Before, it kept only the tool-name faults, although `skill_cap.judge()`
  returns the size. Found while grading skill-cost-full's no-transcript case, where the run had to run
  skill_cap.py itself. Selftest extended with a 9,000-byte body. Selftest passes.
- Iteration 2 reran only single-skill-target, the case whose with-skill run failed. The listing-totals case was
  not rerun because its with-skill run passed 5/5.
- SKILL.md unchanged. Its steps and output format were followed in every with-skill run that ran the script.

## Known limits

- One grader (the author), using the strict wording in `graders/`.
- Two cases only. The verdict cannot reach WIN or LOSS below six cases; more cases are needed to decide.
- Fixture descriptions are filler-padded (the "more" words). Graders do not depend on the padding.
- Some runs had Bash calls denied by the child session's permission rules; those denials did not change any
  listing figure, because the scripts ran.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals forge/skill-cost/skill-cost.listing --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| listing-totals-per-skill | 2/5 | 2/5 | yes |
| single-skill-target | 3/4 | 0/4 | no |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 1 won / 0 lost / 1 tied.
