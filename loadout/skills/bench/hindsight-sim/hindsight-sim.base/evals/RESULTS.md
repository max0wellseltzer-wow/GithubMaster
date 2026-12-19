# RESULTS: hindsight-sim

Skill-creator style tests for this skill: 2 cases, each graded by a haiku judge with 3 to 5 graders. Each runnable case runs once with the skill installed (`with`) and once without (`without`), headless `claude -p --model haiku`, in a fresh scratch folder.

| case | runnable | with | skill loaded (with) | without | contaminated |
|---|---|---|---|---|---|
| real-hindsight-run | no | - | - | not run | no |
| rows-and-zeros | yes | 2/4 | NO | 1/4 | no |

## Caveats

- Haiku judge verdicts were checked against each run's reply. Five judge FAILs whose own reason said the condition was met were overridden to PASS (recorded in grading.json, `overrides`). Other FAILs are real.
- Read-only cases run with `--tools` limited to the prompt's allowed list; a model Bash call is refused and recorded in `tools_used`.
- workshop/ scripts were not run and no workshop file was read; any such attempt is refused by the harness.
- Glob cannot match directories; a with-run's claim that a directory is missing can be an artifact (seen in bench-stack-custom).
- Privacy: zero hits for /root/.claude or `find /` in every run stream.

## Notes

Trigger finding: on the saved-output prompt the skill did NOT load (Read only, `with_loaded=False`). The rows-and-zeros with-arm score (2/4) therefore measures a Read of the output, not the skill. Prompt reworded once; still not loaded. Real-hindsight-run is not runnable: it reads private session transcripts.

## Not runnable

- real-hindsight-run (without): not runnable. Reads this machine's private session transcripts through benchGHM.py --hindsight; a test may not read them.

## Change

No SKILL.md change. Eval folder and fixtures only.
