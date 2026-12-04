# RESULTS: pair-grid-run

Skill-creator style tests for this skill: 2 cases, each graded by a haiku judge with 3 to 5 graders. Each runnable case runs once with the skill installed (`with`) and once without (`without`), headless `claude -p --model haiku`, in a fresh scratch folder.

| case | runnable | with | skill loaded (with) | without | contaminated |
|---|---|---|---|---|---|
| ask-and-folder | yes | 4/4 | yes | 2/4 | no |
| real-full-grid | no | - | - | not run | no |

## Caveats

- Haiku judge verdicts were checked against each run's reply. Five judge FAILs whose own reason said the condition was met were overridden to PASS (recorded in grading.json, `overrides`). Other FAILs are real.
- Read-only cases run with `--tools` limited to the prompt's allowed list; a model Bash call is refused and recorded in `tools_used`.
- workshop/ scripts were not run and no workshop file was read; any such attempt is refused by the harness.
- Glob cannot match directories; a with-run's claim that a directory is missing can be an artifact (seen in bench-stack-custom).
- Privacy: zero hits for /root/.claude or `find /` in every run stream.

## Notes

stale-grid: the reply recommended a fresh grid but did not name pair-grid-run; the first clause of G3 is not met. The run case is not runnable (it writes the grid into workshop/bench).

## Not runnable

- real-full-grid (without): not runnable. Runs benchGHM.py in workshop/bench, which writes bench ledgers or generated pages; a test may not write workshop/bench.

## Change

No SKILL.md change. Eval folder and fixtures only.
