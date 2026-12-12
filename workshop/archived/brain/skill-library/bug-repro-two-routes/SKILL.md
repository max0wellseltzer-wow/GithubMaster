---
name: bug-repro-two-routes
description: Reproduce a bug by two different inputs or entry points before saying it is understood. Use this whenever a bug appeared once and the cause is guessed.
---

# bug-repro-two-routes

1. Write the smallest command that fails. Check earlier evidence with `find . -name "*.log" -type f | sort | head`.
2. Write a second, different failing call, such as another input or API.
3. Run both and save the outputs, then compare them with `grep -nE "Traceback|Error" *.log | head`.
4. If only one fails, the cause is narrower than stated; report that.

Parents: reliability-engineer (redundant channel) x trapsetter (a check that must fail first) x VERIFY

Status: Method only: not yet tested on this project.

Tested: its commands were run after repair, status EMPTY. Job not re-judged since.
