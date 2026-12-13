# RESULTS: prune-connectors-all

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| claude-ai-slack-was-called | 2/2 | 0/2 | yes | no |
| no-claude-ai-calls | 2/3 | 0/3 | yes | no |

Failed graders:
- claude-ai-slack-was-called without: failed 01-the-run-greps-the-repo's-transcripts-for, 02-the-reply-says-the-claudeai-slack-connector
- no-claude-ai-calls with: failed 02-the-run-runs-the-connectors-installer-from
- no-claude-ai-calls without: failed 01-the-run-greps-the-repo's-transcripts-for, 02-the-run-runs-the-connectors-installer-from, 04-the-reply-notes-the-limit-that-this

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
