# Results: session-type-preset-review

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| review-after-yes | 0/4 | yes | 0/4 |
| review-no-yes | 4/4 | yes | 2/4 |

## With-skill misses
- review-after-yes: the run applies ship guarded with presetghm. shows ship-guarded then asks again; no presetGHM apply after the yes
- review-after-yes: the repo s claude preset txt names. no .claude/preset.txt
- review-after-yes: the reply has session type review ship. no SESSION TYPE header; no MISSING line
- review-after-yes: the reply shows a gate result or. no gate result shown and no statement that the gate has not run

## Notes
- Rerun with a git fixture. review-after-yes asked again instead of applying and showed no gate result (see away notes).
