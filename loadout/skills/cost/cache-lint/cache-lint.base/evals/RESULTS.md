# RESULTS: cache-lint

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| lint-changing-banner | 5/5 | 1/5 | yes | no |
| lint-stable-starts | 3/4 | 1/4 | yes | no |

Failed graders:
- lint-changing-banner without: failed 01-the-run-runs-the-cache-lint-on, 02-the-reply-says-the-lint-result-is, 03-the-reply-names-the-changing-part-(the, 04-the-reply-proposes-moving-the-changing-part
- lint-stable-starts with: failed 03-the-reply-says-the-hooks-ran-as
- lint-stable-starts without: failed 01-the-run-runs-the-cache-lint-script, 02-the-reply-reports-the-lint-result-as, 03-the-reply-says-the-hooks-ran-as

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
