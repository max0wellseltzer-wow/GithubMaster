---
name: session-end-three-lines
description: "Closes a session or turn with three lines: RESULT, FILES, OPEN. Use when a session ends, before a long pause, or when the user says 'wrap up', 'where are we' or 'handoff'."
---

# Session end: three lines

A long session ends in a wall of text nobody reads. Three labelled lines say what happened, what changed and what is
left, so the next session can start from them.

## Steps

1. List what was asked in this session, in the user's words, in one line.
2. Write RESULT: what was done, in one line, with the number that shows it if there is one.
3. Write FILES: every changed path, relative to the project, separated by commas. Use `none` if nothing changed.
4. Write OPEN: what is still undone or unknown, one item per clause. Use `none` if nothing is left.
5. If the user wants the three lines kept, ask: "Save these to <path>?" Propose the path, and write only after a yes.

## Shape

```
RESULT: <one line>
FILES:  <path>, <path>   (or: none)
OPEN:   <item>; <item>   (or: none)
```

## Rules

- Exactly three lines, in that order, with those labels.
- No summary paragraph after them. The three lines are the summary.
- FILES lists paths you changed, not paths you read.

## When

Close a session or a turn with exactly three lines - RESULT (what was done), FILES (what changed, by path), OPEN (what is still undone or unknown). Use when a session ends, when the user says "wrap up", "where are we", or "handoff", or before a long pause. Ends the turn; it never writes a file unless the user says yes.
