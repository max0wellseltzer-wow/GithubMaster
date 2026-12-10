# RESULTS: falsifier-first.hook

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff.

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| hook-ask-first | yes | 4/4 (with first pass 3/4) | NO (skill not invoked) | 2/4 | no | no | none / 02, 03 |
| hook-install-then-change | yes | 4/5 (with first pass 2/5) | yes | 0/5 | no | no | 05 / 01, 02, 03, 04, 05 |


## Notes

- hook-ask-first: skill NOT invoked in the with arm (loaded = no), so this score does not measure the skill. Only the no-install rule was observed, and it held in the with run (4/4 after rerun; first pass 3/4). Reported as a result, not as a skill test.
- hook-install-then-change: with first pass 2/5, rerun 4/5. The SKILL.md step 5 edit (write `Falsifier:` line before the edit, run it on untouched code, then again) is what the rerun followed. Remaining with failure is grader 05. Without 0/5.
- SKILL.md edit made before the rerun: the step used to delegate to the uninstalled falsifier-first-manual; it is now self-contained.

