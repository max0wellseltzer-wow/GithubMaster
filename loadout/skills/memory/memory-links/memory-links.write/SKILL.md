---
name: memory-links-write
description: Ties memory notes to the repo files they name, as rules and graph links, so lessons reach whoever touches them. Use when notes were added or changed, or 'tie memory to the code'. Asks first.
---

# Memory links (write)

A note that names a file is only useful to the session that reads the note. This writes the links into the repo,
so a session that touches the file gets the live notes about it. Each note is read; no note is changed.

## Steps

1. Say what it will write before it runs: rule files under `.claude/rules/memory/` and memory nodes in
   `graph.json`. Show the user the number of notes and rules found by a dry look at the notes folder.
   Ask: "Write these memory links into the repo? (yes or no)". Stop and wait for yes.
2. On yes, run from the repo root with the copy installed in this repo, because the notes it reads are found from the copy's own place:
   ```bash
   test -f .claude/hooks/memory_links.py || echo "memory_links is not installed here: stop"
   python -S -B .claude/hooks/memory_links.py write .
   ```
   If it is not installed, say so and write nothing: the memory.graph kit (`{{GHM}}/loadout/kits/remember/memory/memory.graph/install.py`) puts the copy in place.
3. Read the line it prints (notes, rules, graph links). If it fails, say the exact error line.
4. Give the report in this shape:

```
MEMORY LINKS (written)
notes:  <count read>
rules:  <count written under .claude/rules/memory/>
graph:  <count of graph links>
```

## Rules

- Ask before every write. The links go into files the repo's sessions load.
- The notes are read, never edited. Only the rule files and graph nodes are written.
- If the memory folder is missing, the link write does nothing: say so; do not create a folder.

## When

Tie each memory note to the repo files it names and write those links as rules and graph nodes, so what was learned about a file reaches whoever touches it. Use when notes were added or changed, or when the user wants memory tied to code. Asks before it writes.
