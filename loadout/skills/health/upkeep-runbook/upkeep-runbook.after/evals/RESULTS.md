# upkeep-runbook-after: eval results

Skill: `loadout/skills/health/upkeep-runbook/upkeep-runbook.after/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| gate-asks-first | yes | 4/4 | yes | 2/4 | no | |
| gate-yes-reports | yes | 4/4 | yes | 3/4 | no | |

## Notes

gate-asks-first: with arm listed the checks and asked the exact question. gate-yes-reports: one run, GATE PASS.

## Change

None to SKILL.md.
