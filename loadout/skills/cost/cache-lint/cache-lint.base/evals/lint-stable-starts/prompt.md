---
tags: [cost]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Before I add the release-notes session-start hook to this repo, check that what the repo's session starts print is
the same from one start to the next, so the prompt cache can be reused. Tell me the result and what the lint named.
