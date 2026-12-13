# RESULTS: syntax-sweep.tree

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| tree-finds-old-break | yes | 3/4 | yes | 2/4 | no | no | 03 / 02, 03 |
| tree-unknown-kinds-note | yes | 4/4 | yes | 3/4 | no | no | none / 02 |


## Notes

- tree-finds-old-break: with 3/4 (fails 03), without 2/4 (fails 02, 03). Grader 03 is not hand-checked.
- tree-unknown-kinds-note: with 4/4, without 3/4 (fails 02). The with arm noted the unknown kinds, as the skill says.
- No SKILL.md change.

