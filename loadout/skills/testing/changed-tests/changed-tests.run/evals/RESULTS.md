# RESULTS: changed-tests.run

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| run-fail-then-fix | yes | 4/4 | yes | 1/4 | no | no | none / 01, 03, 04 |
| run-money-change | yes | 4/4 | yes | 1/4 | no | no | none / 01, 02, 03 |


## Notes

- run-money-change and run-fail-then-fix: with 4/4 both; without 1/4 both (fails 01, 03, 04 / 01, 02, 03). Clear gap for the bare run; the with arm ran the kit and reported the failing selection.
- No SKILL.md change.

