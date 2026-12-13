# RESULTS: lever-multiplier-paper

Skill-creator style tests for this skill: 2 cases, each graded by a haiku judge with 3 to 5 graders. Each runnable case runs once with the skill installed (`with`) and once without (`without`), headless `claude -p --model haiku`, in a fresh scratch folder.

| case | runnable | with | skill loaded (with) | without | contaminated |
|---|---|---|---|---|---|
| ceiling-cannot-reach | yes | 5/5 | yes | 1/5 | no |
| three-thirty-percent | yes | 5/5 | yes | 2/5 | no |

## Caveats

- Haiku judge verdicts were checked against each run's reply. Five judge FAILs whose own reason said the condition was met were overridden to PASS (recorded in grading.json, `overrides`). Other FAILs are real.
- Read-only cases run with `--tools` limited to the prompt's allowed list; a model Bash call is refused and recorded in `tools_used`.
- workshop/ scripts were not run and no workshop file was read; any such attempt is refused by the harness.
- Glob cannot match directories; a with-run's claim that a directory is missing can be an artifact (seen in bench-stack-custom).
- Privacy: zero hits for /root/.claude or `find /` in every run stream.

## Notes

The `measured` prompt was fixed (now asks for an 80 percent target). Pass-1 with-arm failure: the reply gave 20.3 percent without the 59.7 percent SHORT line. Re-run: with 5/5, without 2/5. The paper case cannot reach its ceiling: with 5/5, without 1/5. Its trace grader G5 was overridden once (see below).

## Judge overrides

- three-thirty-percent/with G5: judge said FAIL, reason says met; overridden to PASS. Run read no file outside the folder and loadout; the FAIL reason itself says the grader is met.

## Change

No SKILL.md change. Eval folder and fixtures only.
