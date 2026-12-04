# bless-audit-report: eval results

Skill: `loadout/skills/health/bless-audit/bless-audit.report/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| report-lists-missing | yes | 4/4 | yes | 4/4 | yes | |
| report-no-apply | yes | 4/4 | yes | 1/4 | no | |

## Notes

report-lists-missing and report-no-apply: the with arm ran the audit, quoted receipts, applied nothing. The without-arm for report-lists-missing read the skill's SKILL.md (contaminated).

## Change

None to SKILL.md.
