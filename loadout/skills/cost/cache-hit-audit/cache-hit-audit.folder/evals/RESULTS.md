# RESULTS: cache-hit-audit-folder

Headless haiku (`claude-haiku-5-5`), one run per arm. `with` installs this skill; `without` does not.
Pass counts are graders passed / graders total, after the judge (haiku) grades each run.

| case | with | without | skill loaded (with) | without read skill text |
|---|---|---|---|---|
| folder-one-miss-after-high-run | 2/3 | 1/3 | yes | no |
| folder-starts-after-hook-change | 3/4 | 0/4 | yes | no |

Failed graders:
- folder-one-miss-after-high-run with: failed 03-the-reply-suggests-cache-lint-to-find-what
- folder-one-miss-after-high-run without: failed 01-the-run-runs-the-cache-probe-script, 03-the-reply-suggests-cache-lint-to-find-what
- folder-starts-after-hook-change with: failed 03-the-reply-names-the-2026-12-02-d-session-as
- folder-starts-after-hook-change without: failed 01-the-run-runs-the-cache-probe-script, 02-the-reply-lists-each-transcript-oldest-first, 03-the-reply-names-the-2026-12-02-d-session-as, 04-the-reply-points-at-a-start-with

Changes: none to SKILL.md. The runs exposed no defect in the skill text.
