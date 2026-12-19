---
tags: [testing]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Before I trust the green test suite for src/cart.py, run the planted-bug check. If a bug gets past the tests, close that
gap, then tell me the result.
