---
tags: [bench]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---
Which of our sheets have headroom, meaning bare is right 3 to 7 of 10 times? Use route-table.txt in this folder (the bench table of bare runs per sheet and model) and report each sheet. The bench's usage ledger is copied into this folder as ledger/usage.jsonl (one JSON row per run, same fields as the bench's usage.txt). Use only the copies in this folder.
