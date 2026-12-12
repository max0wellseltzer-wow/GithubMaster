---
name: session-claim-extract
description: Extracts the claims a session made and traces each to a file or command output present in the session. Use this whenever a final report asserts results.
---

# session-claim-extract

1. List each claim in the final report, one per line.
2. For each, find the file or output line that supports it with Grep.
3. Mark SUPPORTED, UNSUPPORTED or SELF-CITED, where the only support is another claim.
4. Print the three counts and the unsupported list first.

Parents: citogenesis-check (walk a claim to primary evidence) x report-replay (parse a report for checkable claims) x HONESTY

Status: Method only: not yet tested on this project.
