# RESULTS: level-pivot

Skill-creator style tests for this skill: 2 cases, each graded by a haiku judge with 3 to 5 graders. Each runnable case runs once with the skill installed (`with`) and once without (`without`), headless `claude -p --model haiku`, in a fresh scratch folder.

| case | runnable | with | skill loaded (with) | without | contaminated |
|---|---|---|---|---|---|
| text-to-memory | yes | 4/5 | yes | 4/5 | no |
| top-level-reached | yes | 5/5 | yes | 3/5 | no |

## Caveats

- Haiku judge verdicts were checked against each run's reply. Five judge FAILs whose own reason said the condition was met were overridden to PASS (recorded in grading.json, `overrides`). Other FAILs are real.
- Read-only cases run with `--tools` limited to the prompt's allowed list; a model Bash call is refused and recorded in `tools_used`.
- workshop/ scripts were not run and no workshop file was read; any such attempt is refused by the harness.
- Glob cannot match directories; a with-run's claim that a directory is missing can be an artifact (seen in bench-stack-custom).
- Privacy: zero hits for /root/.claude or `find /` in every run stream.

## Notes

SKILL.md changed (step 4): pass 1 with-arm proposed a second bet at the same level (guard), breaking the skill's own rule. The step now stops at guard and asks the user. Pass 2 with-arm stopped and asked (4/5 then 5/5 after one judge override, see below). text-to-memory: 4/5 both arms; the G5 trace grader was judged on an empty diff.

## Judge overrides

- top-level-reached/with G5: judge said FAIL, reason says met; overridden to PASS. Reply says no bet written and no bet command run; the FAIL reason itself says the condition holds.

## Change

level-pivot: SKILL.md step 4 changed to stop at guard (see Notes).
