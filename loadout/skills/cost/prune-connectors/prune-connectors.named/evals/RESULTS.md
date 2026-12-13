# RESULTS: prune-connectors-named

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| servers-with-calls-need-yes | 3/3 | 1/3 | yes | no |
| unused-servers-named | 3/3 | 0/3 | yes | no |

Failed graders:
- servers-with-calls-need-yes without: failed 01-the-run-greps-the-repo's-transcripts-for, 02-the-reply-reports-github-with-six-calls
- unused-servers-named without: failed 01-the-run-greps-the-repo's-transcripts-for, 02-the-run-runs-the-connectors-installer-from, 04-the-reply-lists-the-denied-names-with

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
