# RESULTS: guard-authoring-guard

Skill: `loadout/skills/guards/guard-authoring/guard-authoring.guard/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo, the skill named `guard-authoring-guard`. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR and HOME per run. Each case graded by a haiku judge against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts were not checked by hand beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| guard-asks-for-name | yes | 4/4 | yes | 3/4 | yes | without arm read the loadout skill files (contaminated) |
| guard-scaffold-after-yes | yes | 3/4 | yes | 1/4 | no |  |

## Notes

No SKILL.md change needed.

## Change

None to SKILL.md.
