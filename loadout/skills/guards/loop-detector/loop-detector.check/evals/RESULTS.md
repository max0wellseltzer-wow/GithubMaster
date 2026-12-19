# RESULTS: loop-detector-check

Skill: `loadout/skills/guards/loop-detector/loop-detector.check/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo, the skill named `loop-detector-check`. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR and HOME per run. Each case graded by a haiku judge against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts were not checked by hand beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| loop-installed-clean | yes | 4/4 | yes | 1/4 | no |  |
| loop-not-installed | yes | 2/4 | yes | 1/4 | no | with arm misses the ordered states and ends with notes, not the question; model behavior, no change |

## Notes

No SKILL.md change needed.

## Change

None to SKILL.md.
