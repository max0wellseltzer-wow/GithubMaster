---
name: verdict-contract
description: Require a fixed last line and count replies that break it, so verdicts are parsed by code instead of read by eye. Use when a script consumes model output.
---

# verdict-contract

1. State the exact last line format.
2. Parse the last match only; drafts may include earlier ones.
3. Report unparsed counts. Never guess a verdict from prose.

Parents: Video's output requirements x exam.py

Status: Method only: not yet tested on this project.
