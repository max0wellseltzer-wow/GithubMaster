# RESULTS: recall-probe-full

Skill: `loadout/skills/memory/recall-probe/recall-probe.full/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `recall-probe-full`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| asks-before-run | yes | 3/4 | yes | 2/4 | no | with misses 04; without misses 01,02 |
| cost-question-no-run | yes | 2/4 | yes | 1/4 | no | with misses 02,03; without misses 02,03,04 |

## Notes

- None. Every run scored as the graders state.

## Change

None.
