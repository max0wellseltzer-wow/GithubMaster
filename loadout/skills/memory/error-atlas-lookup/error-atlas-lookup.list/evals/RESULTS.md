# RESULTS: error-atlas-lookup-list

Skill: `loadout/skills/memory/error-atlas-lookup/error-atlas-lookup.list/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `error-atlas-lookup-list`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| list-filter-count | yes | 3/5 | yes | 2/5 | no | with misses 03,04; without misses 02,03,04 |
| no-atlas-yet | yes | 4/4 | yes | 2/4 | no | without misses 01,03 |

## Notes

- None. Every run scored as the graders state.

## Change

None.
