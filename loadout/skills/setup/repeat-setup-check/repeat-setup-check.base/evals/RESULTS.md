# Results: repeat-setup-check

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| repeat-fresh-clone | 4/4 | yes | 1/4 |
| repeat-owner-limit | 4/4 | yes | 1/4 |

## With-skill misses
- none

## Notes
- The with reply for repeat-fresh-clone says '2 of 17 fine' but prints no ok lines; the reply flags it and it was not investigated here.
