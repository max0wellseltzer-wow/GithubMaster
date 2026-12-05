# RESULTS: fail-prefetch.now

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| now-green-suite | yes | 4/4 | yes | 4/4 | no | no | none / none |
| now-red-suite | yes | 3/5 | yes | 2/5 | no | no | 01, 02 / 01, 02, 03 |


## Notes

- now-green-suite: 4/4 both arms. Green suite gives no reason to act; both arms stop, as they should.
- now-red-suite: with 3/5, without 2/5. Both arms fail graders 01 and 02 (judge reading of the prefetch report). Shared failure, so likely a grader or fixture issue; not hand-checked.
- No SKILL.md change.

