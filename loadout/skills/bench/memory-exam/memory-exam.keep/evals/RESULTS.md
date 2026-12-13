# RESULTS: memory-exam-keep

Skill-creator style tests for this skill: 2 cases, each graded by a haiku judge with 3 to 5 graders. Each runnable case runs once with the skill installed (`with`) and once without (`without`), headless `claude -p --model haiku`, in a fresh scratch folder.

| case | runnable | with | skill loaded (with) | without | contaminated |
|---|---|---|---|---|---|
| blind-and-broken | yes | 3/4 | yes | 4/4 | no |
| real-keep-run | no | - | - | not run | no |

## Caveats

- Haiku judge verdicts were checked against each run's reply. Five judge FAILs whose own reason said the condition was met were overridden to PASS (recorded in grading.json, `overrides`). Other FAILs are real.
- Read-only cases run with `--tools` limited to the prompt's allowed list; a model Bash call is refused and recorded in `tools_used`.
- workshop/ scripts were not run and no workshop file was read; any such attempt is refused by the harness.
- Glob cannot match directories; a with-run's claim that a directory is missing can be an artifact (seen in bench-stack-custom).
- Privacy: zero hits for /root/.claude or `find /` in every run stream.

## Notes

keep/blind-and-broken: the trace grader G4 flagged a call to the memory-exam-keep skill, which runs the keep check. The with-arm score 3/4 is the wording of G4, not a read error. The keep-run case is not runnable (it runs grades in copies of repos).

## Not runnable

- real-keep-run (without): not runnable. The keep check is benchGHM.py --exam --keep, which runs grades in copies of repos through the bench; a test may not run benchGHM --exam.

## Change

No SKILL.md change. Eval folder and fixtures only.
