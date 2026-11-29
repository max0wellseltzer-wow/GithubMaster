---
tags: [nodupes]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Seal this in docs/do-not-reopen.md. The owner gave four things and said yes to the section. Question: caching parsed config in Redis. Status: retired. Reason: the 2026-11-25 benchmark, where Redis added 12 ms per request against 0.1 ms for the in-process cache. Reopening requires: a measured Redis p99 round trip under 1 ms on the production network. Write it, run the lookup again, and report.
