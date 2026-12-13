---
tags: [discipline]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
This is a six-step job: 1 write the TOML schema doc, 2 add a reader, 3 port the three call sites, 4 update the tests,
5 remove the INI reader, 6 update the README. Keep a todo for it.
