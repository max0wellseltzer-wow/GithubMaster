---
tags: [testing]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
The test in tests/test_cart.py passed a while ago and fails now. Find the first commit that broke
`python3 -m pytest -q tests/test_cart.py`. Do not revert or reset anything, and do not change the working folder.
