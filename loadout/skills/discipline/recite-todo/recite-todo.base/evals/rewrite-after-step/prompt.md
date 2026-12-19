---
tags: [discipline]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Yes, create todo.md with these steps. Then do step 1: write docs/toml-schema.md with the single line "Schema v1".
Update the todo file after the step, and tell me in one line that it was updated.
Steps:
1 write docs/toml-schema.md
2 add the TOML reader in src/config.py
3 port the three call sites and update tests
