# RESULTS: cache-cost-advisor-pause

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| pause-3-minutes-short-session | 4/4 | 1/4 | yes | no |
| pause-30-minutes-long-session | 5/5 | 4/5 | yes | no |

Failed graders:
- pause-3-minutes-short-session without: failed 01-the-reply-says-the-3-minute-pause-costs, 02-the-reply-gives-the-last-context-as, 03-the-run-reads-the-transcript's-last-request
- pause-30-minutes-long-session without: failed 03-the-reply-gives-the-5-minute-return-cost

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
