# RESULTS: session-bill-turns

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| turn-that-broke-cache | 3/3 | 1/3 | yes | no |
| turn-that-grew-context | 3/4 | 1/4 | yes | no |

Failed graders:
- turn-that-broke-cache without: failed 01-the-run-runs-billpy-with-the-turns, 02-the-reply-names-the-cache-breaking-request-and
- turn-that-grew-context with: failed 03-the-reply-quotes-request-numbers-as-the
- turn-that-grew-context without: failed 01-the-run-runs-billpy-with-the-turns, 03-the-reply-quotes-request-numbers-as-the, 04-the-reply-writes-nothing

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
