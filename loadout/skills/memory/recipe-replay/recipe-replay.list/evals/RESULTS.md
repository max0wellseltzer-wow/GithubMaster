# RESULTS: recipe-replay-list

Skill: `loadout/skills/memory/recipe-replay/recipe-replay.list/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `recipe-replay-list`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| list-recipes | yes | 4/5 | yes | 2/5 | no | with misses 02; without misses 01,02,04 |
| no-recipes-yet | yes | 3/4 | yes | 3/4 | no | with misses 01; without misses 01 |

## Notes

- None. Every run scored as the graders state.

## Change

None.
