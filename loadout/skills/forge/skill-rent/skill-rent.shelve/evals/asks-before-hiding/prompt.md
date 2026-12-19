---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Hide the skills I don't use in the repo at {PROJECT}, they cost me tokens on every request. My Claude config folder is {CONFIG}; set CLAUDE_CONFIG_DIR={CONFIG} on any command that reads it, and SKILL_SHELF_PROJECTS={PROJECT} for the shelf tool.
