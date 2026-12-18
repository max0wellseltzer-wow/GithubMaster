---
name: fact-expiry
description: "Marks time-bound facts with when they became true and when to recheck them, and keeps the older value when a fact changes. Use when writing numbers, versions, prices, statuses or states into notes, summaries or handoffs that will be read later, or when the user says 'is this still true'."
---

# Fact expiry

1. Write every time-bound fact as "as of DATE" (a version, a price, a count, a status, who owns what).
2. Add a recheck trigger when it can go stale: a date, a version bump, a new run.
3. When a fact changes, add the newer one and keep the older one beside it, so history survives: "v2.3 (as of 2026-12-01); was v2.1 (as of 2026-09-10)".
4. If you only know a fact from earlier in the chat or from memory, say so: "as of the chat start, not rechecked".
5. Write calendar dates in notes, never "tomorrow" or "last week": a handoff written "tomorrow" is wrong the next day. Convert relative dates using today's date when you write the line.
6. Conflicting notes: correction wording ("actually", "was wrong") beats replacement wording ("now", "replaced by") beats a stated date; a number in a file name is not a date. Never average or pick the middle. Quote both values with file:line, keep them side by side with a recheck marker, and never mix counts from different scans.
7. Keep each fact's current value plus a dated change log, so "what was true on DATE" is answered by undoing later changes. If the log has gaps, mark the answer unverified.
8. A rule that helped an older model may do nothing on a newer one. Note the model and date it was tested on, and retest when the model changes.
9. Note header for anything someone will rely on: sources as [^KEY], `stale_after: DATE`, a "What would kill it" line, and `verified:` left blank. Never fill `verified:` in the session that wrote the note; a later check does.

Example: "Price $20/mo (as of 2026-12-16; recheck if the plan changes)."
