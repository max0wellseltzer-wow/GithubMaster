# RESULTS: token-count-exact

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

Not runnable: `ask-for-model`. Calls the paid counter API with a named model; no key here.
Not runnable: `exact-with-model`. Calls Anthropic's token counter over the network; needs an API key (none here, no ANTHROPIC_API_KEY).

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
