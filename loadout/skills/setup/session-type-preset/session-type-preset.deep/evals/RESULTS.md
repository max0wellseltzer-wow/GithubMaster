# Results: session-type-preset-deep

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| deep-after-yes | 4/4 | yes | 0/4 |
| deep-no-yes | 4/4 | yes | 2/4 |

## With-skill misses
- none

## Notes
- Rerun with a git fixture (see away notes). deep-after-yes applied lean-long; the first run had stopped partway at the graphify step.
