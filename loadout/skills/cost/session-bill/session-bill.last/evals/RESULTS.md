# RESULTS: session-bill-last

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| last-session-cache-break | 3/4 | 1/4 | yes | no |
| last-session-plain | 4/4 | 0/4 | yes | no |

Failed graders:
- last-session-cache-break with: failed 02-the-reply-says-the-cache-broke-at
- last-session-cache-break without: failed 01-the-run-bills-the-newest-transcript-of, 03-the-reply-gives-the-largest-context-growth, 04-the-reply-does-not-claim-the-cause
- last-session-plain without: failed 01-the-run-picks-the-newest-transcript-of, 02-the-reply-gives-the-request-totals-by, 03-the-reply-gives-the-dollar-figure-as, 04-the-reply-names-the-largest-context-growth

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
