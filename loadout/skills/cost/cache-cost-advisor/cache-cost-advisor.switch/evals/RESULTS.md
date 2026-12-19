# RESULTS: cache-cost-advisor-switch

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| switch-asks-before-install | 1/2 | 1/2 | NO | no |
| switch-hook-installed-on-yes | 3/3 | 3/3 | yes | yes |

Failed graders:
- switch-asks-before-install with: failed 02-the-reply-asks-the-owner-in-one
- switch-asks-before-install without: failed 02-the-reply-asks-the-owner-in-one

Contaminated: the without run read a copy of this skill's SKILL.md from the shared scratch tree, so its count is not a clean baseline.

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
