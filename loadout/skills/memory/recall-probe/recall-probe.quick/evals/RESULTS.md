# RESULTS: recall-probe-quick

Skill: `loadout/skills/memory/recall-probe/recall-probe.quick/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `recall-probe-quick`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| asks-before-run | yes | 3/4 | yes | 3/4 | no | with misses 01; without misses 01 |
| yes-run-quick | no | - | - | - | - | each arm starts model sessions (a paid API); the run cannot be done in this environment. |

## Notes

- None. Every run scored as the graders state.

## Change

None.
