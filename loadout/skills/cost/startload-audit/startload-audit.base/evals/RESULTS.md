# RESULTS: startload-audit

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

Not runnable: `ask-before-run`. Starts real headless sessions (paid API calls) and writes rows to the bench usage file in the GithubMaster checkout; not here.
Not runnable: `measure-after-yes`. Starts real headless sessions (paid) and writes rows into the checkout's bench usage file; not here.

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
