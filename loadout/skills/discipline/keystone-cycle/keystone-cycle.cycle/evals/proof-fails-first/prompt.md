---
tags: [discipline]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Run one keystone cycle: make parse_rows in src/csv_rows.py reject an empty row with a ValueError, instead of returning
an empty list item. Keep the existing tests. Report in the cycle shape.
