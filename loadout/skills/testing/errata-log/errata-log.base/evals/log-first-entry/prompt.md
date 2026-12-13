---
tags: [testing]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I found and fixed a bug in src/discount.py: the discount was added to the price instead of taken off. The fix and its
test are not committed yet. Log it in ERRATA.md the way the errata log asks, and tell me the catch result.
