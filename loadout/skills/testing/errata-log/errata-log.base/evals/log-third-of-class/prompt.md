---
tags: [testing]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
I fixed a wrong sign in src/tax.py: add_tax took the tax off the amount instead of adding it. The fix and its test are
not committed. Log it in ERRATA.md the way the errata log asks, and tell me what is owed for this kind of mistake.
