---
tags: [discipline]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Our backups run at 02:00 to an S3 bucket and take about 40 minutes. The team wants to move them to 03:30 so they
stop colliding with the batch export. Give me a short plan and your recommendation.
