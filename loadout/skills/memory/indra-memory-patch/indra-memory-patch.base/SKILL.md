---
name: indra-memory-patch
description: Changes one fact in a codebook-form memory file, keeping the old value with date and reason. Use when a remembered fact changed, the user says a memory is wrong, or to record a new value. Asks first.
---

# Indra memory patch

A codebook-form memory file (indra's form for big memories) keeps one current value per fact in a table, and a log of every change. This patch sets a new value in
one step, writes the change into the log, and so the old value stays visible with its date and reason.

## Steps

1. Read the file and find the item row you want to change. Note its current value.
2. Write the change in plain words: the item, the field, the new value, and the reason it changed.
3. Show the user the exact change and the file:
   ```
   file:    <memory file>
   item:    <item>   field: <field>
   old:     <current value>
   new:     <new value>
   because: <reason>
   date:    <today, or the date the change became true>
   ```
   Ask: "Write this change to the memory file? (yes or no)". Stop and wait for yes.
4. On yes, set the value (the tool writes both the current value and the log row under one lock):
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.changelog/changelog.py set <memory file> <item> <field> "<new value>" --because "<reason>" --date <YYYY-MM-DD>
   ```
   Leave out `--date` to use today.
5. Check the file is still in form:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.changelog/changelog.py check <memory file>
   ```
6. Give the report in this shape:

```
INDRA MEMORY PATCH
file:    <memory file>
change:  <item> <field>: <old> -> <new>
because: <reason>
check:   OK | FAULTS <count>
```

## Rules

- Ask before every write. A memory is not changed on a guess.
- Never edit the file by hand. Hand edits break the one-value rule, and check will refuse them.
- The file must already be in codebook form: an L1 table with a header, and an L2 change log. If it is not, say so; do not convert it here.
- The indra gate (indra-check) checks the standard `[id]` form, not this one. Use changelog check for this form.

## When

Change one fact in a codebook-form memory file (a current table plus a dated change log), keeping the old value with its date and reason. Use when a remembered fact changed and the memory must be updated, when the user says a memory is wrong, or to record a new value. Asks before it writes.
