# RESULTS: mutation-plants.run

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| run-all-caught | yes | 4/4 (with first pass 3/4; without first pass 2/4) | yes | 3/4 | no | no | none / 03 |
| run-one-missed | yes | 3/4 (with first pass 4/4; without first pass 3/4) | yes | 4/4 | no | no | 04 / none |


## Notes

- run-all-caught: with first pass 3/4, rerun 4/4; without first pass 2/4, rerun 3/4 (fails 03). Fixture change: runner output made to match the documented `PLANTS PASS (n of m caught)` line; the first-pass numbers ran on the old output.
- run-one-missed: with first pass 4/4, rerun 3/4 (fails 04); without 4/4. The rerun with arm failed grader 04 on the MISSED-line reporting; the judge reading is not hand-checked, and the first pass passed. Noise is likely; flagged as open.

