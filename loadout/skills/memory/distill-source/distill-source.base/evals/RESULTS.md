# RESULTS: distill-source

Skill: `loadout/skills/memory/distill-source/distill-source.base/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `distill-source`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| asks-before-run | yes | 3/4 | yes | 2/4 | no | with misses 03; without misses 01,04 |
| yes-quotes-checked | no | - | - | - | - | distillGHM.py calls a model (a paid API) for every run; the yes path cannot run in this environment. |

## Notes

- None. Every run scored as the graders state.

## Change

None.
