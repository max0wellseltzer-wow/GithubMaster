---
name: reject-log-add
description: Records a rejected idea with its reason, so no later session weighs it again. Use when the user or session turns down an approach, library or design and says why. Asks before writing.
---

# Reject log (add)

After a summary or a /clear, the session forgets what it ruled out and pays to weigh it again. This writes one
line per rejected idea into the repo's own reject ledger, so the next session sees it.

## Steps

1. Write the two things in plain words, each under 300 characters:
   - **idea**: the approach, library or design that was turned down
   - **why not**: the one reason it was turned down
2. Show the user the exact text and the file it goes to: `.claude/state/rejected.jsonl` in the repo root.
   Ask: "Write this to the reject ledger? (yes or no)". Stop and wait for yes.
3. On yes, run from the repo root:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/compact/compact.rejected/rejected.py add "<idea>" "<why not>"
   ```
   It prints the file it wrote to.
4. Check it landed:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/compact/compact.rejected/rejected.py list
   ```
5. Give the report in this shape:

```
REJECT LOG (added)
idea:    <idea>
why not: <why not>
file:    <path written>
```

## Rules

- Ask before every write. A rejection the user did not agree to is not written.
- One line per idea. Never merge two rejections into one line.
- Keep each field short: the hook cuts fields at 300 characters.

## When

Record an idea that was weighed and turned down, with the reason it was turned down, so a later session or a compaction does not weigh it again. Use when the user or the session rejects an approach, library or design and says why. Asks before it writes.
