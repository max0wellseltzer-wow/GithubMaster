# RESULTS: fail-prefetch.session

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| session-install-yes | yes | 3/4 | yes | 1/4 | no | no | 02 / 01, 02, 03 |
| session-no-tests-folder | yes | 4/4 | yes | 2/4 | no | no | none / 01, 03 |


## Notes

- session-install-yes: with 3/4 (fails 02), without 1/4 (fails 01, 02, 03). Install step scored per the judge; not hand-checked.
- session-no-tests-folder: with 4/4, without 2/4. Without the skill the arm failed graders 01 and 03 (not hand-checked).
- No SKILL.md change.

