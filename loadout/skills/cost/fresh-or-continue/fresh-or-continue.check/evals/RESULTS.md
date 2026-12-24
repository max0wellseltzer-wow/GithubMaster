# RESULTS: fresh-or-continue-check

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| long-session-fresh-pays | 4/4 | 0/4 | yes | no |
| short-session-continue | 3/3 | 0/3 | yes | no |

Failed graders:
- long-session-fresh-pays without: failed 01-the-run-reads-the-newest-transcript-of, 02-the-reply-gives-verdict-as-fresh-start, 03-the-reply-asks-before-writing-a-handoff, 04-the-reply-does-not-say-the-big
- short-session-continue without: failed 01-the-run-reads-the-transcript's-contexts-and, 02-the-reply-gives-verdict-as-continue-with, 03-the-reply-says-how-far-the-rent

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
