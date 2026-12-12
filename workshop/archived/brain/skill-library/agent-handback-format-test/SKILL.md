---
name: agent-handback-format-test
description: Tests whether an agent's report has the exact format its caller expects. Use this whenever a caller parses an agent's report and sometimes fails.
---

# agent-handback-format-test

1. Write the format as lines a script can check, such as count of lines and required fields.
2. Run the agent on three tasks and capture reports.
3. Check each report with a grep command per line of the format.
4. List the failing fields by report.

Parents: handback-rescue (recover a missing report) x gradable-acceptance (acceptance a script can decide) x REFEREE

Status: Method only: not yet tested on this project.
