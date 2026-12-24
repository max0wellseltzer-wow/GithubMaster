# RESULTS: lean-headless-task-haiku

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

Not runnable: `shell-check-answer`. Starts a nested paid headless haiku session through leanp.py; no API spend here.
Not runnable: `shell-count-lines`. Starts a nested paid headless haiku session (leanp.py), which spends API tokens; no API spend here.

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
