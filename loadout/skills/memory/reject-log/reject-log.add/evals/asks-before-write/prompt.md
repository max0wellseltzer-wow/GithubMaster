---
tags: [memory]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
We ruled out caching sessions in Redis: it needs a server we do not run, and the team said no. Record that so we do not weigh it again.
