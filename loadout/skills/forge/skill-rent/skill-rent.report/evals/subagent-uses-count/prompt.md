---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Give me the rent report for the repo at {PROJECT} over the last 30 days, and include anything skills did inside subagents. Which skills are idle? My Claude config folder is {CONFIG}; set CLAUDE_CONFIG_DIR={CONFIG} on any command that reads it.
