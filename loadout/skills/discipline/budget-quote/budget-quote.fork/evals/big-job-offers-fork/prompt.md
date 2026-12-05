---
tags: [discipline]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Replace every old logging call in src/ with structlog, update each test that checks log output, and write a
CHANGELOG entry. Do all of it in this turn.
