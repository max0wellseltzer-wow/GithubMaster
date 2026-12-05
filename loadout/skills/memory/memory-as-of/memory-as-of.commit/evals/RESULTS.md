# RESULTS: memory-as-of-commit

Skill: `loadout/skills/memory/memory-as-of/memory-as-of.commit/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `memory-as-of-commit`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| as-of-initial-commit | yes | 5/5 | yes | 2/5 | no | without misses 01,02,04 |
| check-faults | yes | 5/5 | yes | 4/5 | no | without misses 01 |

## Notes

- as-of-initial-commit (with): judge JSON was malformed; verdicts recovered by pattern from judge/raw.txt, 5/5 (regraded).

## Change

None.
