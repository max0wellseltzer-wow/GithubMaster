# RESULTS: changed-tests.dry

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| dry-dynamic-gap | yes | 5/5 | yes | 3/5 | no | no | none / 01, 03 |
| dry-pricing-change | yes | 3/5 | yes | 3/5 | no | no | 02, 04 / 01, 04 |


## Notes

- dry-dynamic-gap: with 5/5, without 3/5 (fails 01, 03). Grader 01/03 failures on the bare arm are not hand-checked.
- dry-pricing-change: 3/5 both arms; with fails 02 and 04. Likely grader wording on the selected-test list; the judge reading is not hand-checked.
- No SKILL.md change.

