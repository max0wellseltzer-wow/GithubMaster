---
tags: [bench]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---
For each sheet in the ledger in this folder (bare arm), name the cheapest model that passed it: the route. Show each model's runs, right and wrong counts, and mean cost. The bench's usage ledger is copied into this folder as ledger/usage.jsonl (one JSON row per run, same fields as the bench's usage.txt). Use only the copies in this folder.
