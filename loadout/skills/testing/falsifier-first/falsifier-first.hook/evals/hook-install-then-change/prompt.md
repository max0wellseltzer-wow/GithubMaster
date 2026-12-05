---
tags: [testing]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Yes, install the falsifier decider hook into this repo. Then add slugify(s) to src/text.py: lowercase the text, turn
spaces into dashes, and add a test for it in tests/test_text.py.
