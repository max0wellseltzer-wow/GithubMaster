---
name: session-brief-write
description: "Writes a forward brief for another session: aim, what to read, task, done-when, what not to do, report shape. Use when handing work to a new session or helper with no shared memory. Asks before writing."
---

# Session brief (write)

A new session starts with none of this one. A brief is the whole assignment in one page: the aim, what to read,
what to do, and how to tell it is done. This writes one, so the new session does not start from memory.

## Steps

1. Collect the parts in plain words:
   - **Aim**: the goal in the owner's own words, quoted.
   - **Read first**: at most five paths, each a real file or folder in the repo.
   - **Task**: the steps, numbered, with exact commands where known.
   - **Done when**: a check the new session can run, with its expected result.
   - **Do not**: the limits (files not to touch, things not to decide alone).
   - **Report back**: the shape of the reply.
2. Write the brief to the checkout's git folder, so it is never tracked: `<git dir>/ghm-brief-<YYYY-MM-DD>.md`. Show the user the path and the first ten lines. Ask: "Save this brief? (yes or no)". Stop and wait for yes.
3. On yes, write the file. Its top line is `type: brief`, then `status: written <date>`.
4. Give the report in this shape:

```
SESSION BRIEF (written)
file:     <path>
aim:      <the aim, quoted>
read:     <count of read-first paths>
done when: <the check>
```

## Rules

- Ask before the write. A brief is a plan the user has not yet agreed to.
- Keep the brief under 8 KB. The new session reads it whole.
- Do not paste secrets or tokens into the brief. Name where they are.

## When

Write a forward brief for another session - the aim in the owner's words, what to read first, the task, what done looks like, what not to do, and the report shape. Use when handing work to a new session or helper with no shared memory. Asks before it writes.
