---
name: reject-log-list
description: Show the ideas this repo's sessions turned down and why, so a session does not weigh them again. Use when the user asks what was ruled out, before proposing an approach that may have been refused, or after a compaction. Reads only.
---

# Reject log (list)

The reject ledger keeps every rejected idea and its reason. The hook shows only the last day's rejections, at most
15, when a session starts. This reads the whole ledger, so older rejections show too.

## Steps

1. Show what the hook would show (the last day, newest 15):
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/compact/compact.rejected/rejected.py list
   ```
2. Show the whole ledger, every line, oldest first:
   ```bash
   cat .claude/state/rejected.jsonl
   ```
   Each line is JSON: `t` is the time in seconds, `idea` and `why` are the text. If the file is missing, the ledger is empty.
3. If an idea in the new proposal matches a line, do not propose it again. Say which line blocks it.
4. Give the report in this shape:

```
REJECT LOG
rows:      <count in the whole file>
blocking:  <idea and why, for each one that matches the new proposal, or none>
```

## Rules

- Read only. Never edit the ledger here; use the reject-log add version for that.
- A rejection can be reopened, but only with new facts. Say what the new fact is.
