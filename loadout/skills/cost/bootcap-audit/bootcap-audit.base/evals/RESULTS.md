# RESULTS: bootcap-audit

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| bootcap-commit-list | 2/4 | 1/4 | yes | no |
| bootcap-heavy-start | 5/5 | 2/5 | yes | no |

Failed graders:
- bootcap-commit-list with: failed 03-the-reply-gives-the-open-issues-list-the, 04-the-reply-gives-a-start-total-with
- bootcap-commit-list without: failed 01-the-run-measures-the-start-output-file, 03-the-reply-gives-the-open-issues-list-the, 04-the-reply-gives-a-start-total-with
- bootcap-heavy-start without: failed 02-the-reply-gives-a-table-with-item, 03-the-billing-module-section-gets-a-pointer, 04-the-reply-states-a-start-total-in

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
