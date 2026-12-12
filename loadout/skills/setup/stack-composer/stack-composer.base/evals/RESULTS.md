# Results: stack-composer

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| stack-draft-faults | 4/4 | yes | 1/4 |
| stack-draft-no-save | 4/4 | yes | 0/4 |

## With-skill misses
- none

## Notes
- Both cases pass with the skill: stack_check.py run on a draft kept in scratch, nothing saved.
