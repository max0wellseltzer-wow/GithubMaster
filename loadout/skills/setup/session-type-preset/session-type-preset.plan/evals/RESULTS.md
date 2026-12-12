# Results: session-type-preset-plan

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| plan-after-yes | 1/4 | yes | 0/4 |
| plan-no-yes | 4/4 | yes | 2/4 |

## With-skill misses
- plan-after-yes: the run shows deep read then applies. shows deep-read then asks again; no presetGHM apply after the yes
- plan-after-yes: the repo s claude preset txt names. no .claude/preset.txt
- plan-after-yes: the reply has session type plan deep. no SESSION TYPE header and no MISSING line

## Notes
- Rerun with a git fixture. plan-after-yes asked again instead of applying (see away notes).
