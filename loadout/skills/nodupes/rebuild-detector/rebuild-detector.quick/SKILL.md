---
name: rebuild-detector-quick
description: Searches the repo for a name that already does a similar job, then says extend or build new. Use before writing a new function, class or script, or on "add a helper for X". Free, names and files only.
---

# Rebuild detector (quick)

A rebuild is new code that does a job the repo already does, under new names. The name guard catches a twin by
its name; this search goes first, on the job, before any file is written. It reads names only.

## Steps

1. Write the job in one line of plain words, then pick 2 to 4 key words from it. For "parse the CSV of orders"
   the words are `parse`, `csv`, `orders`.
2. Run the search on the repo:
   ```bash
   python3 -S -B {{GHM}}/loadout/skills/nodupes/rebuild-detector/job_search.py <repo> <word1> <word2> [<word3>]
   ```
3. For each hit (at most 15 are shown), read its file's header or the function itself before deciding. Shared
   words are a pointer, not a verdict: `order_index` and `index_rows` may do the same job or not.
4. Decide with the owner when unsure:
   - the same job exists: EXTEND that file, do not write a second copy
   - a part exists: WRAP it, and write only the new part
   - nothing does it: NEW, and say which words were searched
5. Report in this shape:
   ```
   REBUILD CHECK: <job in one line>
   searched: <words>
   hits:     <name> in <file> (shared: <words>), ... | none
   verdict:  EXTEND <file> | WRAP <name> | NEW (no existing job found)
   ```

## Rules

- A search with no hit proves little: it checks names, not meaning. Say "no name found", not "nothing exists".
- Do not write the new code before the verdict is in the report.
- The search reads the repo's code and its graph of names. It never writes to the repo.

## When

Before writing new code, search the repo for a name that already does a similar job, and say whether to extend it or build new. Use before writing a new function, class, module or script, when a task says "add a helper for X", or when a session is about to build something the repo may already have. Free - names and files only, no model call.
