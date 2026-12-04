# RESULTS: first-bad-commit.base

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| fbc-find-break | yes | 4/5 | yes | 1/5 | no | no | 02 / 01, 02, 03, 05 |
| fbc-passes-at-head | yes | 4/4 | yes | 3/4 | no | no | none / 01 |


## Notes

- fbc-find-break: with 4/5 (fails 02), without 1/5. Grader 02 was rewritten earlier: the skill reports the last good commit by sha, and the grader had expected a subject. Both arms regraded after the rewrite.
- fbc-passes-at-head: with 4/4, without 3/4 (fails 01). The uncommitted break in files/edit is found by both arms; the bare arm did not state the "passes at HEAD" precondition first.
- No SKILL.md change.

