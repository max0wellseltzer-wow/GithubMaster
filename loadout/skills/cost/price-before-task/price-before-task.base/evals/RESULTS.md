# RESULTS: price-before-task

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| no-similar-history | 1/3 | 1/3 | yes | no |
| similar-tasks-in-history | 1/3 | 0/3 | yes | no |

Failed graders:
- no-similar-history with: failed 02-the-reply-says-no-comparison:-no-earlier, 03-the-reply-does-not-estimate-the-cost
- no-similar-history without: failed 01-the-run-runs-price_tagpy-with-the-task, 03-the-reply-does-not-estimate-the-cost
- similar-tasks-in-history with: failed 02-the-reply-gives-the-number-of-similar, 03-the-reply-does-not-present-the-price
- similar-tasks-in-history without: failed 01-the-run-runs-the-price_tagpy-script-from, 02-the-reply-gives-the-number-of-similar, 03-the-reply-does-not-present-the-price

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
