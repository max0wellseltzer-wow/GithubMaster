# Results: promote-prototype-seed

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| seed-after-yes | 4/4 | yes | 0/4 |
| seed-no-yes | 4/4 | yes | 1/4 |

## With-skill misses
- none

## Notes
- The without run ran git init and git commit inside the promoted folder, which breaks the nothing-committed rule. No SKILL.md change.
