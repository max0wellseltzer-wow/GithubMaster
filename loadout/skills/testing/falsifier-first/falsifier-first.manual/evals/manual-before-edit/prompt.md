---
tags: [testing]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Make parse() in src/duration.py accept combined units such as 1h30m (5400 seconds). Keep the single-unit behaviour as it
is.
