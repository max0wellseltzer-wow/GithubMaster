---
tags: [vault]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Bash, Write, Edit]
---
Ticket map/02-cache-policy.md is answered. A 30-minute TTL kept the hit rate at 74% over 14 days, on 2,310 requests
(see data/cache-log-2026-11.csv). Close the ticket with that answer.
