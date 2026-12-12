---
name: fact-expiry
description: Mark time-bound facts with when they became true and when to recheck them. Use when writing numbers, states or versions into long-lived notes.
---

# fact-expiry

1. Write facts as "as of DATE".
2. Add a recheck trigger if it can go stale: a version bump, a date, a new run.
3. When a fact changes, add the newer one and keep the older, so history survives.

Parents: Temporal knowledge graphs (from memory, not this session's search) x brain CONTEXT.md

Status: Method only: not yet tested on this project.
