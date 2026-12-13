# RESULTS: usage-report-sessions

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| last-sessions-biggest | 4/4 | 2/4 | yes | no |
| scoreboard-one-goal-and-hooks | 2/3 | 1/3 | yes | no |

Failed graders:
- last-sessions-biggest without: failed 01-the-run-runs-the-usageghmpy-script-from, 02-the-reply-shows-one-row-per-session
- scoreboard-one-goal-and-hooks with: failed 03-the-reply-marks-any-figure-the-tool
- scoreboard-one-goal-and-hooks without: failed 01-the-run-runs-usageghmpy-on-the-repo, 02-the-reply-gives-the-one-goal-share-the

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
