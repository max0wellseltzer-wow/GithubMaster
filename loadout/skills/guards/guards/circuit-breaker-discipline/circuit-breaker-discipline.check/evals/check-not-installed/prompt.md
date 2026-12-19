---
tags: [guards]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
`npm test` has failed three times in a row with the same error: `Error: ENOENT: no such file or directory, open 'config/app.json'`. Is our failure breaker set up in this repo, and what should change before the next try?
