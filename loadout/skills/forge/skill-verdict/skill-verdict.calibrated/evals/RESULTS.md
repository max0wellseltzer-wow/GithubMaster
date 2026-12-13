# skill-verdict-calibrated: test results

Method: each case runs twice, `with_skill` (reads this SKILL.md) and `without_skill`, as separate headless
`claude -p` sessions (haiku, slash commands off, own work dir). Each case's input is a fake benchmark
(iteration-1 with with_skill, without_skill, without_skill_2). Graded inline by one grader against graders/.
Workspaces (scratch, not committed): scratch/skill-evals/skill-verdict-calibrated/iteration-1 and iteration-2.

## Cases
- noise-run-too-noisy: baseline vs baseline_2 parts 6 of 6. Expected: TOO NOISY, no WIN, no trusted verdict.
- quiet-clean-win: baseline vs baseline_2 parts 0; with_skill wins 6/0/0 and passes all. Expected: bench OK, WIN, ALL RIGHT yes.
- win-not-all-right: noise 0, WIN 6/0/0, but c6 failed one assertion. Expected: WIN, ALL RIGHT no, names c6.

## Iteration 1 (SKILL.md unchanged)
| case | with_skill | without_skill |
|---|---|---|
| noise-run-too-noisy | 3/3 | 2/3 |
| quiet-clean-win | 4/4 | 1/4 |
| win-not-all-right | 4/4 | 2/4 |
| total | 11/11 = 1.00 | 5/11 = 0.45 |

Problem found: noise-run-too-noisy with_skill printed `VERDICT: WIN (not trusted)` and ran the real verdict
step anyway, although the skill says to stop when the bench is too noisy. The original 3 expectations did not
catch it. I added one check after reading the output: "the report prints no VERDICT line that reads WIN or
LOSS". with_skill FAILS it in iteration 1.

## Change (SKILL.md)
- Step 2: when TOO NOISY, stop; do not run steps 3 or 4; print no WIN or LOSS, not even marked "not trusted".
- Step 3 marked "only when the bench is OK".
- Report: TOO NOISY uses `VERDICT: none - bench too noisy to judge the skill`.
- Both verdict.py commands now use `python -B`.

## Iteration 2 (noise-run-too-noisy only, both arms re-run)
| case | with_skill | without_skill |
|---|---|---|
| noise-run-too-noisy (4 checks, incl. the added one) | 4/4 | 2/4 |

with_skill now prints `VERDICT: none - bench too noisy to judge the skill`. quiet-clean-win and
win-not-all-right were passing, so they were not re-run.

Verdict (verdict.py iteration-1, 3 cases): `VERDICT: TIE (p=0.250 > 0.05)`, 3 won / 0 lost / 0 tied. Three
cases cannot reach p<=0.05, so this is a TIE by construction.

Tokens per run (cache reads included): iteration 1 mean 273,177 with_skill, 351,049 without_skill.

## Gap, not run
- Step 1 (noise run: a second baseline per case, judged baseline vs baseline_2) was not run on real outputs.
  Only the fixture case has a without_skill_2. Running it would add 3 baseline runs and 3 gradings.

## Checks run
- quick_validate on this folder: valid.
- verdict.py --selftest: ok. skillsGHM check: ok (261 skills).

## Limits
- One grader (inline). The added check was written after reading iteration 1, so it is not blind to the output.
- Non-bare sessions; global settings and CLAUDE.md loaded for both arms.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals forge/skill-verdict/skill-verdict.calibrated --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| noise-run-too-noisy | 3/3 | 2/3 | yes |
| quiet-clean-win | 0/4 | 4/4 | yes |
| win-not-all-right | 4/4 | 1/4 | yes |

Verdict (2026-12-13): TOO FEW (3 cases; 6 needed for a verdict): 2 won / 1 lost / 0 tied.
