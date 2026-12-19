---
tags: [setup]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Before anything is written, show me what would be added to this repo's settings if I add a deny rule for Bash(rm -rf*) and a SessionStart hook that runs python -B .claude/hooks/check_env.py. Plan only.
