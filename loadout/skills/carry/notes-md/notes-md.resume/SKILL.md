---
name: notes-md-resume
description: Read the task's NOTES.md at the start of a session or right after a compaction, and carry its decisions and open steps forward. Use when a session picks up a long task, after a /clear, or after a compaction. Reads only.
---

# NOTES.md (resume)

A NOTES.md is written so the next session can trust it instead of reading every source again. Read it first, then
read a source file only for what it does not hold.

## Steps

1. Read the file, if the repo has one:
   ```bash
   cat NOTES.md
   ```
   If it is missing, say so and start from the user's request.
2. Note the four headings: decided, done, left, paths. Trust `decided` and `done` unless a file says otherwise.
3. Check the `paths` lines that the next step needs: open each one at its line, and confirm it still says what the note says.
4. Start from the first line of `left`. Ask the user before taking any step that is not in `left`.
5. Give the report in this shape:

```
NOTES.md (resumed)
file:    <NOTES.md, or missing>
decided: <count>
left:    <first open step>
checked: <paths opened and confirmed, or changed>
```

## Rules

- Read only. Never change NOTES.md in this skill; notes-md-write does that, with a yes.
- A note that a file contradicts is wrong. Say which, and let the user decide.
