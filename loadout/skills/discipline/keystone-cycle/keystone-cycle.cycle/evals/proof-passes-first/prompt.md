---
tags: [discipline]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Keystone cycle on the date parser: make parse_iso in src/dates.py accept an ISO date with a time zone offset, like
2026-11-03T10:00:00+02:00. Go.
