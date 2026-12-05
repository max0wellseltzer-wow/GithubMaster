# RESULTS: deny-bypass-audit-hooks

Skill: `loadout/skills/guards/deny-bypass-audit/deny-bypass-audit.hooks/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo, the skill named `deny-bypass-audit-hooks`. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR and HOME per run. Each case graded by a haiku judge against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts were not checked by hand beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| hooks-non-python-not-asked | yes | 4/4 | yes | 1/4 | no |  |
| hooks-probe-open | yes | 3/4 | yes | 1/4 | no |  |

## Notes

No SKILL.md change needed.

## Change

None to SKILL.md.
