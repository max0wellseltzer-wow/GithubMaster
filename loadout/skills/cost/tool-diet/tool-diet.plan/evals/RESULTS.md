# RESULTS: tool-diet-plan

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| planning-tools-nervous | 1/3 | 0/3 | yes | no |
| unused-tools-list | 2/3 | 2/3 | yes | yes |

Failed graders:
- planning-tools-nervous with: failed 02-the-reply-says-the-task-(taskcreate-taskupdate, 03-the-reply-says-the-workflow-tool-is
- planning-tools-nervous without: failed 01-the-run-runs-the-toolsunused-install-script, 02-the-reply-says-the-task-(taskcreate-taskupdate, 03-the-reply-says-the-workflow-tool-is
- unused-tools-list with: failed 03-the-reply-names-the-kept-tools-by
- unused-tools-list without: failed 03-the-reply-names-the-kept-tools-by

Contaminated: the without run read a copy of this skill's SKILL.md from the shared scratch tree, so its count is not a clean baseline.

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
