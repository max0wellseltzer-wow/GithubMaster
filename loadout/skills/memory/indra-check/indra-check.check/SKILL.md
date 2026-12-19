---
name: indra-check-check
description: Check that a memory file is in indra form - one-line L0, one current value per id, no two ids one character apart, no relative dates. Use before trusting or adding to a memory file, after a hand edit, or when the memory gate fails. Reads only.
---

# Indra check (check)

Indra form keeps a memory small and exact: a short always-loaded core, one current value per fact, and a log for
the rest. The check is the same gate the repo runs on memory files. It says what is wrong, and it changes nothing.

## Steps

1. Run the check on each memory file:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.indra/indra_check.py <memory file> [<memory file> ...]
   ```
2. Read the result. Exit 0 means the file is in form. Exit 1 prints one line per fault, for example an id used
   twice, two ids one character apart, or a relative date such as "next week".
3. For each fault, say what would fix it. Do not fix it here: the owner edits the file.
4. Give the report in this shape:

```
INDRA CHECK
file:   <memory file>
result: OK | FAULTS <count>
faults: <one line each, or none>
fix:    <what the owner should change>
```

## Rules

- Read only. The check never edits a file.
- Check every memory file the session will load, not only the one just changed.
- A file the check passes is still not proof its facts are true. Say only that its form is right.
- The gate checks the standard `[id]` form. A codebook-form file (an L1 table and a change log) fails it by design; check that form with `python -S -B {{GHM}}/loadout/kits/remember/memory/memory.changelog/changelog.py check <memory file>` instead.
