---
name: notes-md-write
description: "Updates the task's NOTES.md: decided, done, left, and the paths and line numbers that matter. Use after each step of a long task, before a compaction, or on 'keep notes'. Asks before writing."
---

# NOTES.md (write)

A long task loses its thread at a compaction or a /clear. A short NOTES.md at the repo root keeps the thread: what
is decided, done and left, with the paths that matter. The next session reads it first and trusts it.

## Steps

1. Read the current NOTES.md, if there is one. Note what has changed since it was written.
2. Draft the update in a few lines, in four headings only:
   ```
   # NOTES
   decided: <decisions, each with its reason>
   done: <finished steps, one line each>
   left: <what is still to do, one line each>
   paths: <file:line for each thing a next session must find>
   ```
3. Show the user the draft and the file: `NOTES.md` at the repo root. Ask: "Write this NOTES.md? (yes or no)". Stop and wait for yes.
4. On yes, write the file. Keep it under 40 lines. Remove any line that is no longer true, do not add a date to every line.
5. Give the report in this shape:

```
NOTES.md (written)
decided: <count>
done:    <count>
left:    <count>
paths:   <count>
```

## Rules

- Ask before every write. A note is a record the user has not yet agreed to.
- Delete NOTES.md only when the task is done, and only after the user says yes to the delete.
- Keep NOTES.md out of commits unless the user asks for it; say so when it would be added.

## When

Update the task's NOTES.md at the repo root - what is decided, what is done, what is left, and the paths and line numbers that matter, in a few lines. Use after each step of a long task, before a compaction, or when the user asks to keep notes. Asks before it writes.
