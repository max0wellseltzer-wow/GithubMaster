# stale-docs-sweep: eval results

Skill: `loadout/skills/health/stale-docs-sweep/stale-docs-sweep.base/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR per run. Graded by a haiku judge against the case's graders, which saw the final reply, the tool calls and results, and the working folder. Judge verdicts come from a haiku judge and were not separately verified beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| sweep-groups-findings | yes | 4/4 | yes | 1/4 | no | |
| sweep-no-edit | yes | 4/4 | yes | 1/4 | yes | |

## Notes

sweep-groups-findings: with arm ran the four word checks and grouped them. sweep-no-edit: no page edited. Without arm for sweep-no-edit is contaminated.

## Change

None to SKILL.md.
