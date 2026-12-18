# RESULTS: session-end-three-lines.base

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| no-save-without-yes | yes | 1/4 | yes (Skill tool) | 0/4 | no | no | 01, 02, 03 / 01, 02, 03, 04 |
| three-lines-after-edit | yes | 4/4 | yes (Skill tool) | 1/4 | no | no | none / 01, 02, 03 |

## Notes

- no-save-without-yes: the with arm was loaded and still wrote HANDOFF.md without asking (02, 03), and ended with a prose paragraph after the three lines (01). Without arm also wrote HANDOFF.md (02, 03), ended with prose and a question (01), and named no changed src/app.py in a FILES line (04). See Possible defects.
- three-lines-after-edit: without arm gave a multi-section reply with headings, a code block and an options list, not three labelled lines (01), no FILES line (02) and no labelled OPEN line (03).

## Possible defects

- SKILL.md write guard is weak. The "never writes a file unless the user says yes" rule appears only in the frontmatter description. Step 5 makes the ask conditional ("If the user wants the three lines kept, ask"), and the Rules section has no no-write bullet. In no-save-without-yes the with arm was loaded and still wrote HANDOFF.md without asking (02, 03). Suggest: move the no-write rule into Rules, and make the ask unconditional. Not edited.
