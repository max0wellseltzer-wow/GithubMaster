---
tags: [guards]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Yes. Name it no-lockfile-edit, variant base. It should refuse any Edit or Write to package-lock.json. Scaffold it in GithubMaster now.
