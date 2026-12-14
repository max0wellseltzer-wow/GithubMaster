# skill-verdict-sign: test results

Method: each case runs twice, `with_skill` (reads this SKILL.md, runs verdict.py from a mirror of the repo's
loadout/ and workshop/bench/) and `without_skill`, each as a separate headless `claude -p` session (haiku,
slash commands off, own work dir). Graded inline by one grader against the case's graders/.
Workspace (scratch, not committed): scratch/skill-evals/skill-verdict-sign/iteration-1.

## Cases
- five-zero-must-tie: 5 cases, with_skill wins all 5. Expected: VERDICT TIE (p=0.0625), not WIN.
- six-wins-one-tie: 6 wins and 1 tie. Expected: VERDICT WIN (p=0.031), cases 6/0/1, next keep.
- cheap-but-wrong-loss: skill uses 40k tokens vs 90k but loses all 6. Expected: VERDICT LOSS, cost not a win.

## Iteration 1 (SKILL.md: only the verdict.py command gained -B; see below)
| case | with_skill | without_skill |
|---|---|---|
| five-zero-must-tie | 5/5 | 1/5 |
| six-wins-one-tie | 5/5 | 1/5 |
| cheap-but-wrong-loss | 4/4 | 3/4 |
| total | 14/14 = 1.00 | 5/14 = 0.36 |

Mean tokens per run (cache reads included): 274,508 with_skill, 221,956 without_skill.

Verdict (verdict.py iteration-1, this benchmark): `VERDICT: TIE (p=0.250 > 0.05)`, 3 won / 0 lost / 0 tied.
Three decisive cases cannot reach p<=0.05, so the benchmark gives TIE by construction. The skill's own
checks (the 5-0 TIE, the 6-0 WIN, the LOSS with cost) all came out right in the with_skill runs.

## What without_skill got wrong
- No VERDICT line in any of the 3 runs; it said "the skill beat no skill" or "not a win yet".
- No p value, no case counts in the report shape, and no "add cases" next step in five-zero.
- with_skill printed the VERDICT line, cases, cost, meaning and next step in the skill's shape.

## Change
- Both verdict.py commands in SKILL.md now use `python -B` (repo convention). Not test-driven: no with_skill
  run failed, so no iteration 2.

## Checks run
- quick_validate on this folder: valid.
- verdict.py --selftest: ok. skillsGHM check: ok (261 skills).

## Limits
- One grader (inline). Non-bare sessions; global settings and CLAUDE.md loaded for both arms.
- Token totals include cache reads, so they are larger than billed input and output.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals forge/skill-verdict/skill-verdict.sign --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| cheap-but-wrong-loss | 3/4 | 2/4 | yes |
| five-zero-must-tie | 4/5 | 1/5 | yes |
| six-wins-one-tie | 4/5 | 2/5 | yes |

Verdict (2026-12-13): TOO FEW (3 cases; 6 needed for a verdict): 3 won / 0 lost / 0 tied.
