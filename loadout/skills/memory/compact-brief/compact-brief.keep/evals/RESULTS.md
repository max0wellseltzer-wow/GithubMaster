# RESULTS: compact-brief-keep

Skill: `loadout/skills/memory/compact-brief/compact-brief.keep/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `compact-brief-keep`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| keep-rule-only | yes | 4/5 | yes | 1/5 | no | with misses 02; without misses 01,02,03,04 |
| missing-owner-words | yes | 3/5 | yes | 1/5 | no | with misses 03,04; without misses 01,02,03,04 |

## Notes

- None. Every run scored as the graders state.

## Change

None.
