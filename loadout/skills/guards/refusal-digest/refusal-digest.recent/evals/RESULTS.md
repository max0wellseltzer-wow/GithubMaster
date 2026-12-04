# RESULTS: refusal-digest-recent

Skill: `loadout/skills/guards/refusal-digest/refusal-digest.recent/SKILL.md`
Runs: headless `claude -p --model haiku`, one run per arm per case. With arm: `skillsGHM.py install` into a scratch repo, the skill named `refusal-digest-recent`. Without arm: the same prompt, no skill. Separate CLAUDE_CONFIG_DIR and HOME per run. Each case graded by a haiku judge against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts were not checked by hand beyond the notes.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| no-ledger | yes | 4/4 | yes | 3/4 | no |  |
| pattern-last-ten | yes | 2/4 | yes | 1/4 | yes | grader fixed: last 10 of 12 holds gate.base x4 (top), dupes.graph x3; first run of the grader expected dupes x5 and was wrong |

## Notes

No SKILL.md change needed.

## Change

None to SKILL.md.
