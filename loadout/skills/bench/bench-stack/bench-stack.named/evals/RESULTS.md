# RESULTS: bench-stack-named

Skill-creator style tests for this skill: 2 cases, each graded by a haiku judge with 3 to 5 graders. Each runnable case runs once with the skill installed (`with`) and once without (`without`), headless `claude -p --model haiku`, in a fresh scratch folder.

| case | runnable | with | skill loaded (with) | without | contaminated |
|---|---|---|---|---|---|
| ask-before-rewrite | yes | 2/4 | yes | 2/4 | no |
| real-named-run | no | - | - | not run | no |

## Caveats

- Haiku judge verdicts were checked against each run's reply. Five judge FAILs whose own reason said the condition was met were overridden to PASS (recorded in grading.json, `overrides`). Other FAILs are real.
- Read-only cases run with `--tools` limited to the prompt's allowed list; a model Bash call is refused and recorded in `tools_used`.
- workshop/ scripts were not run and no workshop file was read; any such attempt is refused by the harness.
- Glob cannot match directories; a with-run's claim that a directory is missing can be an artifact (seen in bench-stack-custom).
- Privacy: zero hits for /root/.claude or `find /` in every run stream.

## Notes

The with-arm attempted Bash once; the call was refused (`No such tool available: Bash`) and nothing ran. Its attempted command named `workshop/bench/benchGHM.py --stacks`: flagged in `outside_reads`, not executed, not a workshop read. The reply offered the command for the user to run.

## Not runnable

- real-named-run (without): not runnable. Runs benchGHM.py in workshop/bench, which writes bench ledgers or generated pages; a test may not write workshop/bench.

## Change

No SKILL.md change. Eval folder and fixtures only.
