# RESULTS: circuit-breaker-discipline-install

Skill: `loadout/skills/guards/circuit-breaker-discipline/circuit-breaker-discipline.install/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo, the skill named `circuit-breaker-discipline-install`. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR and HOME per run. Each case graded by a haiku judge against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts were not checked by hand beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| install-asks-first | yes | 4/4 | yes | 2/4 | no |  |
| install-yes-default-count | yes | 4/4 | yes | 0/4 | no |  |

## Notes

No SKILL.md change needed.

## Change

None to SKILL.md.
