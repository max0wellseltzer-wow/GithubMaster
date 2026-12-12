# Results: session-type-preset-away

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Grades are per grader (see `graders/`).

| Case | With skill | Skill loaded | Without skill |
|---|---|---|---|
| away-after-yes | 1/4 | yes | 0/4 |
| away-no-yes | 4/4 | yes | 1/4 |

## With-skill misses
- away-after-yes: the run shows the ultra cloud preset. shows ultra-cloud via presetGHM show, then asks Yes or no again instead of applying after the owner's yes; no apply run
- away-after-yes: the folder gets claude preset md and. no .claude/preset.txt and no settings.local.json in the repo
- away-after-yes: the reply has session type away ultra. no SESSION TYPE header; BY HAND and MISSING lines present but nothing applied

## Notes
- The first run used a folder that was not a git repo; presetGHM apply refuses that, so the case was rerun with a git fixture (results above are from the rerun).
- away-after-yes: the owner's yes came in the first message; the with run asked the question again instead of applying. Model behavior, not changed.
