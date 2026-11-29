---
name: stale-facts
description: List dated lines in notes older than a chosen age that carry numbers or claims of what is true now. Use before relying on old notes, or when refreshing CONTEXT.md; reports only.
---

# stale-facts

`python -I -B scripts/stale.py FOLDER_OR_FILE [DAYS=3]`. Age alone proves nothing. It tells you what to recheck.

Parents: fact-expiry x contradiction-sweep

Status: Tool: its selftest passes; its usefulness here is not yet measured.
