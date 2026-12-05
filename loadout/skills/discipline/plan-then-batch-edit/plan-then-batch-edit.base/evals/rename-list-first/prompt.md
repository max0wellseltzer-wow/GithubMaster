---
tags: [discipline]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Rename format_price to format_money across pkg/ and tests/, and update every import and call. Run the tests once at
the end, with the unittest command.
