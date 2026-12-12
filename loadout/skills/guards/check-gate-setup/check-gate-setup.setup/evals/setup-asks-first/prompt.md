---
tags: [guards]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Put a check gate in this repo so a session cannot end while the tests fail. The test command is `python3 -m pytest -q`.
