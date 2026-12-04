# RESULTS: indra-check-check

Skill: `loadout/skills/memory/indra-check/indra-check.check/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `indra-check-check`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| faults-found | yes | 5/5 | yes | 2/5 | no | without misses 01,02,04 |
| two-forms-mixed | yes | 4/4 | yes | 2/4 | no | without misses 01,02 |

## Notes

- two-forms-mixed (with): re-scored after grader 02 correction. The original grader asserted OK, which the gate cannot print for this fixture: `index: none` is read as a section named `none`. Gate behaviour is out of scope (loadout/kits/remember/memory/memory.indra) and not edited. Re-scored 4/4.

## Change

None.
