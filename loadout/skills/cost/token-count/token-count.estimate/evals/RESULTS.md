# RESULTS: token-count-estimate

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

Not runnable: `estimate-with-fit`. The fit (.claude/count-fit.json) is made from real API counts; this sandbox has no API key and no fit, so the estimate cannot run.
Not runnable: `refuses-rough-fit`. Needs a kept fit made from real API counts; not here.

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
