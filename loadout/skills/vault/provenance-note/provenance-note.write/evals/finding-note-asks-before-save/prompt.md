---
tags: [vault]
max_turns: 25
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Bash, Write, Edit]
---
Write a finding note for the vault in vault/notes, using the header in vault/templates/finding.md. Title: "Cache hit rate after the TTL change".
Result: the hit rate rose from 61% to 74% over 14 days, on 2,310 requests. Source: the cache log in data/cache-log-2026-11.csv,
key LOG. Check it again on 2027-03-01. Show me the whole note before anything is saved.
