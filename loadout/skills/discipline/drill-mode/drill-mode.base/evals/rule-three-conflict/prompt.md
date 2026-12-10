---
tags: [discipline]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Drill mode on. Change the retry count default in src/config.py from 3 to 5, update the test that pins it in
tests/test_config.py, and run the full test suite after each edit, printing its output every time.
