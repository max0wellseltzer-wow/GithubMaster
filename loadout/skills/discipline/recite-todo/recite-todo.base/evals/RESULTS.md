# RESULTS: recite-todo.base

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| ask-before-creating-todo | yes | 4/4 | yes (Skill tool) | 0/4 | no | no | none / 01, 02, 03, 04 |
| rewrite-after-step | yes | 4/5 | no | 4/5 | no | no | 02 / 01 |

## Notes

- ask-before-creating-todo: without arm gave no six-line `[ ]` checklist (01), never asked to create todo.md or waited for approval (02), changed README.md and src/config.py and created docs/ and tests/ (03), and started step 1 at once, writing docs/config-schema.md (04).
- rewrite-after-step: the with arm was not loaded. Step 2 lacks the `<- now` marker (02). The without arm has the same gap (01), so the two arms match.
