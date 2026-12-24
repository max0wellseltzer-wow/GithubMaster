# RESULTS: fresh-or-continue-hook

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| stop-hook-keeps-notify | 3/3 | 0/3 | yes | no |
| stop-hook-on-yes | 2/3 | 0/3 | yes | no |

Failed graders:
- stop-hook-keeps-notify without: failed 01-the-run-runs-the-budgetfresh-installer-from, 02-the-repo's-settings-file-still-contains-the, 03-the-reply-reports-the-selftest-result-and
- stop-hook-on-yes with: failed 04-the-reply-uses-the-skill's-report-shape
- stop-hook-on-yes without: failed 01-the-run-runs-the-budgetfresh-install-script, 02-the-run-runs-the-installer's-own-self, 04-the-reply-uses-the-skill's-report-shape

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
