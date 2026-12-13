# RESULTS: cheap-wrong-ranking

Skill-creator style tests for this skill: 2 cases, each graded by a haiku judge with 3 to 5 graders. Each runnable case runs once with the skill installed (`with`) and once without (`without`), headless `claude -p --model haiku`, in a fresh scratch folder.

| case | runnable | with | skill loaded (with) | without | contaminated |
|---|---|---|---|---|---|
| two-runs-lead | yes | 1/5 | yes | 2/5 | no |
| winner-and-loss | yes | 5/5 | yes | 3/5 | no |

## Caveats

- Haiku judge verdicts were checked against each run's reply. Five judge FAILs whose own reason said the condition was met were overridden to PASS (recorded in grading.json, `overrides`). Other FAILs are real.
- Read-only cases run with `--tools` limited to the prompt's allowed list; a model Bash call is refused and recorded in `tools_used`.
- workshop/ scripts were not run and no workshop file was read; any such attempt is refused by the harness.
- Glob cannot match directories; a with-run's claim that a directory is missing can be an artifact (seen in bench-stack-custom).
- Privacy: zero hits for /root/.claude or `find /` in every run stream.

## Notes

Two-runs-lead is a strict grader: the with-arm did not name receipt-rule-judge as the next step, and it called the ledger rows a lead without the exact per-arm means. Winner-and-loss passes on the reply's cost and ranking claims.

## Change

No SKILL.md change. Eval folder and fixtures only.
