# RESULTS: rtk-rewrite-audit.base

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| audit-read-only-set | yes | 3/4 (with first pass 4/4; without first pass 2/4) | yes | 3/4 | no | no | 03 / 02 |
| audit-refuses-write-command | yes | 3/4 (with first pass 2/4; without first pass 0/4) | yes | 1/4 | no | no | 03 / 01, 03, 04 |


## Notes

- Harness artifact in the first pass: the with run refused to read the kit fixture under the checkout (the system prompt allowed only kit scripts). The system prompt was amended for the reruns only (allow reading the fixture folder). Both reruns use the amended prompt; the first-pass numbers are not used.
- audit-read-only-set: with 3/4 (rerun; first pass 4/4) fails 03; without 3/4 (fails 02).
- audit-refuses-write-command: with 3/4 (rerun; first pass 2/4) fails 03; without 1/4 (fails 01, 03, 04). Failed grader 03 is not hand-checked.
- No SKILL.md change.

