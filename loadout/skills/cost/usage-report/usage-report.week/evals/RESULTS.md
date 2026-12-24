# RESULTS: usage-report-week

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| weekly-cache-write-share-question | 3/3 | 2/3 | yes | no |
| weekly-trend-partial-week | 4/4 | 1/4 | yes | no |

Failed graders:
- weekly-cache-write-share-question without: failed 01-the-run-runs-usageghmpy-with-the-week
- weekly-trend-partial-week without: failed 01-the-run-runs-usageghmpy-with-the-week, 03-the-reply-gives-the-trend-in-plain, 04-the-reply-does-not-set-targets-and

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
