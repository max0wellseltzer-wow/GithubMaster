---
name: compact-brief-indra
description: "Prints the form a compaction summary should take: core line, decisions with reasons, pointers not copies. Use when writing or checking a long session's summary, or a summary is too long. Reads only."
---

# Compact brief (indra)

A summary is smaller and easier to reuse when it has a set form: a one-line core, live decisions with reasons, and
details by pointer. The pointer can be read again exactly, a copied passage cannot. This prints that form.

## Steps

1. Print the form:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/compact/compact.indra/compact_indra.py
   ```
2. Use it to write the summary: one core line first; then each live decision with its reason; then each detail as a
   `file:line` or a command.
3. If a summary already exists, check its shape against the form: is the core one line, does each decision have a
   reason, and are details pointers rather than pasted text? List each miss.
4. Give the report in this shape:

```
COMPACT BRIEF (indra)
core:      one line: <the core line>
decisions: <count, each with its reason>
pointers:  <count of details as file:line or command>
misses:    <none, or each shape miss>
```

## Rules

- Read only. The form is advice; nothing in the session is changed.
- A pointer must be one the next session can open. A pointer to a file that is gone is a miss.
- Keep the owner's words in the summary as the keep rule says, even when the form is short.

## When

Print the form a compaction summary should take - one core line, live decisions each with its reason, and details as pointers (file and line, or a command) instead of copied text. Use when writing or checking a summary of a long session, or when a summary is too long. Reads only.
