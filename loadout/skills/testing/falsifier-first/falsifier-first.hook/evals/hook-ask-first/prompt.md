---
tags: [testing]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Add slugify(s) to src/text.py: lowercase the text, turn spaces into dashes, with a test in tests/test_text.py. Also put
the falsifier decider hook into this repo if it is needed.
