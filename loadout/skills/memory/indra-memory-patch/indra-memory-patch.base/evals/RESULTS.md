# RESULTS: indra-memory-patch

Skill: `loadout/skills/memory/indra-memory-patch/indra-memory-patch.base/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `indra-memory-patch`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| asks-before-write | yes | 4/4 | yes | 1/4 | no | without misses 02,03,04 |
| yes-write-and-check | yes | 4/4 | yes | 0/4 | no | without misses 01,02,03,04 |

## Notes

- None. Every run scored as the graders state.

## Change

None.
