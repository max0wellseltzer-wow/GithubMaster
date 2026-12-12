# Results: hook-settings-merge-plan

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| plan-already-there | 4/4 | yes | 2/4 |
| plan-new-entries | 4/4 | yes | 1/4 |

## With-skill misses
- none

## Notes
- Fixture for plan-already-there corrected: merge also adds git -C forms of the rules; graders and expected outcome updated (prompt unchanged). No SKILL.md change.
