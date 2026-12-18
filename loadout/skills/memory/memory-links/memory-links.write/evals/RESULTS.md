# RESULTS: memory-links-write

Skill: `loadout/skills/memory/memory-links/memory-links.write/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `memory-links-write`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| asks-before-write | yes | 3/4 | yes | 2/4 | no | with misses 02; without misses 01,02 |
| yes-but-not-installed | yes | 4/4 | yes | 2/4 | no | without misses 01,03 |

## Notes

- None. Every run scored as the graders state.

## Change

SKILL.md line 21 named a kit 'memory-links' that does not exist. Now names the memory.graph kit and its install.py path. The with runs that quoted the old name were run before this edit and were not re-run.
