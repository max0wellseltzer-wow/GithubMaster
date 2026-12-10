---
tags: [testing]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Check whether the rtk hook changes results for these read-only commands: `git status`, `git log -3`, `ls`, and
`cat README.md`. Use the rtk-rewrite-audit skill and report the CASES, EXIT! and CUT lines.
