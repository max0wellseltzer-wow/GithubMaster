---
name: bootcap-audit
description: Audits startup material (admit only what most chats need) and turns the rest into pointers. Use when every chat starts heavy, a startup pack keeps growing, or asked 'what belongs in startup'. Reads only.
---

# Startup budget audit (bootcap)

Startup material is sent again on every turn, so each token cut from the start saves a little on every later turn.
The rule: admit an item to the startup only if most chats need it AND missing it would cause redo work. Everything
else gets a path reference.

## Steps

1. List the startup files and anything a start hook prints: the project's CLAUDE.md, a handbrief, an index, and
   the start hook output.
2. Measure each in bytes, then estimate tokens as bytes divided by 4 (say "about"):
   ```bash
   wc -c <file> [<file> ...]
   ```
3. For each item, answer two questions in one line each:
   - Is it needed in most chats? Use the owner's answer, or count how many recent chats used it.
   - Would missing it cause redo work? If yes, say what redo.
4. Keep the items with two yeses. Replace every other item with a one-line pointer to its file.
5. Check the total against the targets from the source page (`workshop/vaults/languages/ops-lean.md`): the default
   startup is "the ~300-token micro pack + the handbrief (600 or less) + a project index (500 or less)".

## Report

```
ITEM              TOKENS  MOST CHATS  REDO IF MISSING  ACTION
<item>            <n>     yes/no      yes/no           keep | pointer
START TOTAL:      <n> tokens about (target: 300 + 600 + 500 from ops-lean.md)
```

## Rules

- Keep an item only with two yeses. "Might be useful" is a no.
- Move the content to its file, and say where the pointer is. Do not delete it.
- Changing the startup files is a file change: ask the owner before editing.

## When

Audit a project's startup material against the rule "admit an item only if most chats need it and missing it causes redo", and turn the rest into one-line pointers. Use when every chat starts heavy, when a handbrief or startup pack keeps growing, or when asked what belongs in the startup.
