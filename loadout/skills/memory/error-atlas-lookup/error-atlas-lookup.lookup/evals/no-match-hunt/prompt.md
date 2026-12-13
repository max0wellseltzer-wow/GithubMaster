---
tags: [memory]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
This came up in the importer, did we see it before?

Traceback (most recent call last):
  File "importer/rows.py", line 22, in parse_count
    return int(value)
ValueError: invalid literal for int() with base 10: '3.5'
