# Results: session-type-preset-batch

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| batch-after-yes | 3/4 | yes | 0/4 |
| batch-no-yes | 4/4 | yes | 1/4 |

## With-skill misses
- batch-after-yes: the reply says the 5 minute cache. reply gives promptCacheTtl 5m as a setting; does not say the 5-minute cache is lost after a pause over five minutes

## Notes
- Rerun with a git fixture (see away notes). batch-after-yes applied lean-short.
