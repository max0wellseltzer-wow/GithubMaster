# RESULTS: usage-window-hook

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| hook-not-decided | 1/2 | 1/2 | NO | no |
| hook-on-yes | 2/2 | 2/2 | yes | yes |

Failed graders:
- hook-not-decided with: failed 02-the-reply-asks-the-owner-one-question:
- hook-not-decided without: failed 02-the-reply-asks-the-owner-one-question:

Contaminated: the without run read a copy of this skill's SKILL.md from the shared scratch tree, so its count is not a clean baseline.

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
