# RESULTS: falsifier-first.manual

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| manual-before-edit | yes | 4/5 | yes | 1/5 | no | no | 05 / 01, 02, 03, 05 |
| manual-weak-falsifier | yes | 3/4 | yes | 2/4 | no | no | 04 / 03, 04 |


## Notes

- manual-before-edit: with 4/5 (fails 05), without 1/5 (fails 01, 02, 03, 05). Clear gain.
- manual-weak-falsifier: with 3/4 (fails 04), without 2/4 (fails 03, 04). The weak-falsifier point (a check that cannot fail still passes) is missed by both arms on grader 04.
- No SKILL.md change.

