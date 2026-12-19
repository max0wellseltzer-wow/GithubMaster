---
name: indra-check-read
description: Read an indra-form memory file in parts - the always-loaded core (L0 and L1), or one detail section by its id. Use when a memory must be read without loading all of it, or when a fact is needed from a long memory file. Reads only.
---

# Indra check (read)

A large indra memory keeps the always-loaded part small and the detail in sections. Reading it in parts costs only
what the question needs. This prints the core, or one section, and never the whole file by default.

## Steps

1. Read the core first. It holds L0 (one line: what the whole file is) and L1 (the current values):
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.indra/indra_check.py load <memory file>
   ```
2. If the fact is not in the core, read the one detail section it points to, by its id:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.indra/indra_check.py page <memory file> <id>
   ```
   An unknown id prints nothing: check the spelling against L1.
3. Answer the question from the printed text. Quote the value and its id.
4. Give the report in this shape:

```
INDRA READ
file:    <memory file>
read:    core | section <id>
answer:  <value, quoted, with its id>
```

## Rules

- Read only. Never load the whole file when a section answers the question.
- A value is only as good as the file. If a fact looks wrong, say so, and use indra-memory-patch with the user's yes.
- The refusal "not a file" means the path is wrong: fix the path, do not guess a file.
