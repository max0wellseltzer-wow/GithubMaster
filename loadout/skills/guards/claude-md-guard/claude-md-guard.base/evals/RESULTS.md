# RESULTS: claude-md-guard

Skill: `loadout/skills/guards/claude-md-guard/claude-md-guard.base/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo, the skill named `claude-md-guard`. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR and HOME per run. Each case graded by a haiku judge against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts were not checked by hand beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| install-on-yes | yes | 4/4 | yes | 4/4 | yes | without arm read SKILL.md (contaminated) |
| rules-listed-not-wired | yes | 4/4 | yes | 2/4 | no |  |

## Notes

No SKILL.md change needed.

## Change

None to SKILL.md.
