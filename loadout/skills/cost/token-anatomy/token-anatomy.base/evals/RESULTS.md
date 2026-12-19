# RESULTS: token-anatomy

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| one-session-big-read | 2/3 | 1/3 | yes | no |
| two-sessions-hook-top | 4/4 | 2/4 | yes | no |

Failed graders:
- one-session-big-read with: failed 03-the-reply-says-the-figures-are-about
- one-session-big-read without: failed 01-the-run-runs-anatpy-from-the-githubmaster, 03-the-reply-says-the-figures-are-about
- two-sessions-hook-top without: failed 01-the-run-runs-the-anatpy-script-from, 02-the-reply-names-the-sessionstart-hook-output

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
