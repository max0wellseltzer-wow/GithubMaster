# Results: hook-settings-merge-merge

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| merge-after-yes | 3/4 | yes | 0/4 |
| merge-no-yes | 4/4 | yes | 3/4 |

## With-skill misses
- merge-after-yes: the run runs the plan again after. no plan run after --apply; the reply claims 'nothing new on a second run' without running it

## Notes
- The plan prints lines the spec did not list (PowerShell form of each Bash(...) deny/ask rule, env GHM_OWNER). The with run did not explain them, so the Rules section of SKILL.md got one line saying so. The runs above used the SKILL.md before that line; the change is not re-run.
- merge-after-yes: the with run applied correctly but claimed a clean second check without running the plan again (grader 4).
