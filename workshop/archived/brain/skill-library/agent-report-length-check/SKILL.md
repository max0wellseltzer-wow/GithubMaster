---
name: agent-report-length-check
description: Checks that an agent's report fits the length it was asked for and holds the claims that matter. Use this whenever subagent reports are long or vague.
---

# agent-report-length-check

1. Count words of the report with `wc -w`.
2. Extract claims that carry paths or numbers.
3. Check each path exists and each number appears in a tool output.
4. Report words per verified claim, and the list of unverified ones.

Parents: report-replay (parse the report for checkable claims) x token-thrift (short answer first) x HONESTY

Status: Method only: not yet tested on this project.
