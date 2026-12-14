# grade-the-grader-static: test results

Method: each case runs twice, `with_skill` (reads this SKILL.md) and `without_skill`, each as a separate
headless `claude -p` session (haiku, slash commands off, own work dir). Graded inline by one grader against
the case's graders/. Workspace (scratch, not committed): scratch/skill-evals/grade-the-grader-static/iteration-1.

## Cases
- static-finds-weak-graders: a csv-dedupe fixture skill whose evals hold 6 graders, some weak, some strong.
- static-leaked-answer: a bisect-helper case whose prompt names the answer (a1b2c3d).
- static-clean-case: a stopwatch case that should flag nothing (fixture expectation, see below).

## Iteration 1 (SKILL.md unchanged)
| case | with_skill | without_skill |
|---|---|---|
| static-finds-weak-graders | 5/6 | 4/6 |
| static-leaked-answer | 5/5 | 4/5 |
| static-clean-case | 0/2 | 0/2 |
| total | 10/13 = 0.77 | 8/13 = 0.62 |

Mean tokens per run (cache reads included): 210,681 with_skill, 203,472 without_skill.

Verdict (verdict.py iteration-1): `VERDICT: TIE (p=0.500 > 0.05)`, 2 won / 0 lost / 1 tied. Three cases
cannot reach p<=0.05 (best possible p is 0.25 with 3 decisive cases), so this is a TIE by construction.

## What failed, and why no change
- with_skill, static-finds-weak-graders: 02-count-stated flagged as weak by question 1. My expectation said
  it should pass. By the skill's own rule (a plain Claude that counts 14 correctly passes it) the flag is right.
  The expectation was wrong, not the skill.
- static-clean-case, both arms: flagged 03 (names timer.log, which a no-skill run echoes from the prompt) and
  02 (checks only the TIME: prefix). Under question 1 both flags are defensible. The case was mis-specified as
  "clean". It is kept as written so the expectation is not moved after the fact.
- without_skill: the clearest gap is format. No run ended with a SUMMARY line; the skill's shape was followed
  in all 3 with_skill runs.

Changes: none. Iteration 2 not run (no skill text change; no failure traced to the skill).

## Checks run
- quick_validate on this folder: valid.
- skillsGHM check: ok (261 skills).

## Limits
- One grader (inline, the same agent that wrote the cases), so grading can be biased toward the expectations.
- Sessions ran non-bare (bare mode has no auth here); the user's global settings and CLAUDE.md still loaded for
  both arms. Slash commands and skills were disabled.
- Not a paid bench run: 6 headless haiku sessions, capped at $1 each.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals forge/grade-the-grader/grade-the-grader.static --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| static-clean-case | 0/2 | 0/2 | yes |
| static-finds-weak-graders | 4/6 | 2/6 | yes |
| static-leaked-answer | 0/5 | 0/5 | yes |

Verdict (2026-12-13): TOO FEW (3 cases; 6 needed for a verdict): 1 won / 0 lost / 2 tied.
