# RESULTS: memory-decay-sweep

Skill: `loadout/skills/memory/memory-decay-sweep/memory-decay-sweep.base/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `memory-decay-sweep`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| cold-list | yes | 4/5 | yes | 1/5 | no | with misses 02; without misses 01,02,03,04 |
| counter-not-running | yes | 5/5 | yes | 1/5 | no | without misses 01,02,03,04 |

## Notes

- None. Every run scored as the graders state.

## Change

None.
