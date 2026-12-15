# RESULTS: screenshot-cost

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| daily-table-picture-cost | 2/3 | 1/3 | yes | no |
| log-page-under-budget | 3/3 | 0/3 | yes | no |

Failed graders:
- daily-table-picture-cost with: failed 01-the-run-runs-the-screenshot-cost-image_costpy-script
- daily-table-picture-cost without: failed 01-the-run-runs-the-screenshot-cost-image_costpy-script, 02-the-reply-gives-the-picture-cost-as
- log-page-under-budget without: failed 01-the-run-runs-image_costpy-with-the-2400, 02-the-reply-gives-the-largest-picture-under, 03-the-reply-says-a-picture-over-1568

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
