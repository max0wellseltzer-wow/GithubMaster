---
tags: [testing]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Audit the rtk hook on these commands: `git status`, `rm -rf build`, and `ls -la`. Use the rtk-rewrite-audit skill and
report the result.
