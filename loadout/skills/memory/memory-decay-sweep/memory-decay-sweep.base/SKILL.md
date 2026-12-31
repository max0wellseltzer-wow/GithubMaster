---
name: memory-decay-sweep
description: Lists memory notes unread for 60 days, least read first. Use when memory is growing too big, on "which notes are dead weight", or before a memory cleanup. Lists only.
---

# Memory decay sweep

Every memory note that loads at start, or that a search reads, costs context on every session. A note that no
session has opened in months may be dead. This lists the cold notes. It never moves, edits or deletes a note.

## Steps

1. Run the sweep from the repo root with the default 60 days (or pass `--days N`):
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.decay/memory_decay.py cold . --days 60
   ```
   Each line gives: the note, how many reads, and its last read (or `never`).
2. If the output says nothing is cold, say so. If the reads file is missing, every note shows as `never`: say the
   read counter is not running yet (it needs the decay hook installed), so the list is not yet a guide.
3. For each cold note, the owner decides. Ask the user, note by note or as a group: keep, merge, or let go.
   Do not change any note in this step.
4. Give the report in this shape:

```
MEMORY DECAY SWEEP
days:    <N>
cold:    <count>
least:   <the three least read notes, with reads and last read>
counter: running | not running yet
decide:  <the question asked of the user>
```

## Rules

- List only. Deleting or moving a note needs the user's yes, given per note.
- A note that was never read is cold only if it is older than the window. Say so when a new note shows up.
- The sweep reads the read counter. It does not judge what a note says.

## When

List the memory notes nobody has read for a long time (default 60 days), least read first, so they can be reviewed and let go. Use when the memory is growing too big, when the user asks which notes are dead weight, or before a memory cleanup. Lists only.
