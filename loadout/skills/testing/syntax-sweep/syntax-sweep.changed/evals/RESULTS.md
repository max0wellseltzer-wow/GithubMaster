# RESULTS: syntax-sweep.changed

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| changed-broken-files | yes | 4/4 | yes | 2/4 | no | no | none / 02, 03 |
| changed-md-not-checked | yes | 4/4 | yes | 2/4 | no | no | none / 01, 03 |


## Notes

- changed-broken-files: with 4/4, without 2/4 (fails 02, 03). Grader 02/03 failures on the bare arm are not hand-checked.
- changed-md-not-checked: with 4/4, without 2/4 (fails 01, 03). syntax_check.py covers .py .json .toml .js .sh only, so .md is out of scope by design.
- No SKILL.md change.

