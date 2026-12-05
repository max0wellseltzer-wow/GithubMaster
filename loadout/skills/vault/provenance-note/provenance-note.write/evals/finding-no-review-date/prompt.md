---
tags: [vault]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Bash, Write, Edit]
---
Write up a finding for vault/notes from data/cache-log-2026-11.csv (source key LOG). Title: "Cache hit rate after the TTL change".
Result: the hit rate rose from 61% to 74% over 14 days, on 2,310 requests. Use the header in vault/templates/finding.md.
I have not said when it should be checked again. Show me the note before anything is saved.
