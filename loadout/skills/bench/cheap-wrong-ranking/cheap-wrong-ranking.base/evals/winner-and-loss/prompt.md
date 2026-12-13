---
tags: [bench]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---
Rank the arms on the wide sheet by cost, from the ledger in this folder. Say which arm is the winner and which are losses. The bench's usage ledger is copied into this folder as ledger/usage.jsonl (one JSON row per run, same fields as the bench's usage.txt). Use only the copies in this folder.
