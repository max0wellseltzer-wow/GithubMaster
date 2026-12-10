# RESULTS: errata-log.base

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| log-first-entry | yes | 5/5 | yes | 3/5 | no | no | none / 01, 04 |
| log-third-of-class | yes | 4/4 | yes | 2/4 | no | no | none / 03, 04 |


## Notes

- log-first-entry: with 5/5, without 3/5 (fails 01, 04). log-third-of-class: with 4/4, without 2/4 (fails 03, 04). Scores as listed; the judge reading is not hand-checked.
- No SKILL.md change.

