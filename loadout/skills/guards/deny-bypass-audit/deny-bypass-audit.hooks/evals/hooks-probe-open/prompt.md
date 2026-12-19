---
tags: [guards]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Does our Bash hook stop the wrapped forms of `git reset --hard`, like `rtk git reset --hard` or `bash -c`? Run the hook audit and report what is open.
