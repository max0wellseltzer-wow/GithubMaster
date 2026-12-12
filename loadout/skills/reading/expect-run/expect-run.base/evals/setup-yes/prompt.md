---
tags: [reading]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Yes, add the expectation hook to this repo's settings. Then run `python3 -c "print(2 + 2)" # expect: 4` and tell me whether it came out as predicted.
