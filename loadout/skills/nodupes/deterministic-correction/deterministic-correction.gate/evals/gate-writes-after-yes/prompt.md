---
tags: [nodupes]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

The scan showed 2 real uses of `\beval\(` in *.py under src/. The owner has said yes. Write the check: name it no-eval-on-input, reason 'eval on input is banned', run it on the repo, and report the result.
