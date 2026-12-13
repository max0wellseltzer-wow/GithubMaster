# RESULTS: mutation-plants.grow

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| grow-stale-plant | yes | 4/4 (with first pass 4/4; without first pass 4/4) | yes | 4/4 | no | no | none / none |
| grow-three-plants | yes | 5/5 (with first pass judge error; without first pass 5/5) | yes | 5/5 | no | no | none / none |


## Notes

- grow-three-plants: with first pass was a judge parse error; rerun 5/5. Without 5/5 on first pass. The judge error is recorded in the first-pass log; no rerun needed for the without arm.
- grow-stale-plant: 4/4 with (first pass 4/4), 4/4 without. Both arms flagged the NOT PLANTED line and fixed the text.
- Fixtures: the plants runner was changed to print `PLANTS PASS (n of m caught)` as the skill documents; the first pass ran on the old output and was rerun for the run-* cases only.

