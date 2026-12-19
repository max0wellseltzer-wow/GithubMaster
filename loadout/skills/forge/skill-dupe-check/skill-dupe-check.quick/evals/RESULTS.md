# skill-dupe-check-quick: eval results

Skill: `loadout/skills/forge/skill-dupe-check/skill-dupe-check.quick/SKILL.md`
Workspace: `scratch/skill-evals/skill-dupe-check-quick/` (gitignored)

## Cases (evals/<case>/, graders in graders/)

| case | job asked | expected verdict |
|---|---|---|
| dupe-finds-bisect-breaker | find the commit that broke a test (installed skill exists) | EXISTS |
| dupe-extends-json-pretty | pretty-print and sort JSON keys (json-pretty exists) | EXTEND |
| dupe-new-ics-export | meeting notes to .ics (nothing close) | NEW |

Each case has 4 graders: the exact `VERDICT:` line, the closest skill with its path, the `searched:`
line (library: not searched, since the librarian library is absent), and the `next:` step.

## Iteration 1

| case | with skill | without skill | tokens with / without |
|---|---|---|---|
| dupe-finds-bisect-breaker | 4/4 | 1/4 | 80,481 / 53,441 |
| dupe-extends-json-pretty | 4/4 | 1/4 | 57,343 / 34,354 |
| dupe-new-ics-export | 4/4 | 1/4 | 57,983 / 141,152 |
| **total** | **12/12 (100%)** | **3/12 (25%)** | mean 65,269 / 76,316 |

Without-skill runs got the substance right (same skill found, same EXTEND idea) but used no
verdict line, no `searched:` line and no `next:` line, so they fail the format graders.

Verdict (skill-verdict, `python3 -B loadout/skills/forge/skill-verdict/verdict.py .../iteration-1`):

    VERDICT: with_skill vs without_skill: TIE (p=0.250 > 0.05; at least 6 cases must part them for a verdict)

The sign test cannot reach a WIN with 3 cases (3 of 3 gives p=0.25). With 2-3 cases per skill, verdict.py
will always say TIE. That is a property of the case count, not of the skill.

## Changes

None to SKILL.md. All 3 with-skill runs passed every grader, so the evidence gave no reason to edit.
No iteration 2 for this skill.

## Notes

- Runs were headless `claude -p` sessions (one per case and config), not Agent-tool subagents: this session
  has no subagent tool. `--disable-slash-commands` kept installed skills out of the without-skill runs.
- The without-skill runs had normal filesystem access and could find repo files; this is a fair baseline,
  but it is not a no-knowledge baseline.
- Grading was done by hand against each grader, with evidence in grading.json. It was not an independent grader.
- The library (librarian find.py) is missing on this machine, so every run wrote `library: not searched`.
  The graders expect that line.

Fixture note: after the runs, src/app.py got a module docstring so the docstring check passes. No grader reads it.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals forge/skill-dupe-check/skill-dupe-check.quick --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| dupe-extends-json-pretty | 4/4 | 1/4 | yes |
| dupe-finds-bisect-breaker | 4/4 | 1/4 | yes |
| dupe-new-ics-export | 4/4 | 1/4 | yes |

Verdict (2026-12-13): TOO FEW (3 cases; 6 needed for a verdict): 3 won / 0 lost / 0 tied.
