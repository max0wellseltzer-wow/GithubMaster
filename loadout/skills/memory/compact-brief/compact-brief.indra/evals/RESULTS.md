# RESULTS: compact-brief-indra

Skill: `loadout/skills/memory/compact-brief/compact-brief.indra/SKILL.md`
Runs: headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case.
With arm: `skillsGHM.py install` into a scratch repo, the skill named `compact-brief-indra`. Without arm: the same prompt, no skill.
Separate scratch repo, CLAUDE_CONFIG_DIR and HOME per run (never the real ~/.claude). Each case graded by a haiku judge
against its graders (trace = tool calls, outcome = reply and folder state). Judge verdicts are in each grading.json.

| case | runnable | with skill | skill used | without skill | without contaminated | note |
|---|---|---|---|---|---|---|
| draft-misses | yes | 4/5 | yes | 2/5 | no | with misses 04; without misses 01,02,03 |
| write-from-notes | yes | 4/5 | yes | 3/5 | no | with misses 01; without misses 01,02 |

## Notes

- draft-misses grader 04 (with): partial. The reply calls the pasted block copied text and says to replace it with a pointer, but names src/old_excel.py only as an option ('was moved'), not as a pointer to a file outside the repo. Scored 0 as the grader states.

## Change

None.
