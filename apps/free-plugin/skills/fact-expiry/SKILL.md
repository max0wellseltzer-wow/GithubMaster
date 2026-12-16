---
name: fact-expiry
description: "Marks time-bound facts with when they became true and when to recheck them, and keeps the older value when a fact changes. Use when writing numbers, versions, prices, statuses or states into notes, summaries or handoffs that will be read later, or when the user says 'is this still true', 'as of when', 'out of date'."
---

# Fact expiry

1. Write every time-bound fact as "as of DATE" (a version, a price, a count, a status, who owns what).
2. Add a recheck trigger when it can go stale: a date, a version bump, a new run.
3. When a fact changes, add the newer one and keep the older one beside it, so history survives: "v2.3 (as of 2026-12-01); was v2.1 (as of 2026-09-10)".
4. If you only know a fact from earlier in the chat or from memory, say so: "as of the chat start, not rechecked".

Example: "Free plan limit: 20 messages per 5 hours (as of 2026-12-16; recheck if the plan changes)."
