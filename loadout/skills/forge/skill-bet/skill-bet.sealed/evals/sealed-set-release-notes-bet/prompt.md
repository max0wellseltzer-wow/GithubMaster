---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Pre-register a bet before I change my release-notes skill. The evidence is in failures.txt: 3 of 5 runs left out the breaking-changes section. My guess is the skill never asks for breaking changes. The fix is a checklist step that asks for them. Measure it on the same 5 prompts, with and without the skill, one run each. Seal it so I cannot move the target after the results. The pass line is: with-skill passes 4 of 5 prompts, baseline 2 of 5 or less. Try 1 variant only.
