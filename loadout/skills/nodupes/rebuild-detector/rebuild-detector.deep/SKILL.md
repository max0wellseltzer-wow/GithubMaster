---
name: rebuild-detector-deep
description: "Finds whether new code is a rebuild: name search, island check, model judge. Use before committing new code, when a session ends with a new module, or a rebuild is suspected. One small model call."
---

# Rebuild detector (deep)

A rebuild can hide from the name search: the same job, new names, joined to the old code. The island check
catches new code that joins nothing that exists. The judge reads the changed lines beside a list of what exists and says
what redoes an existing file's job or could be simpler. Use this after the quick search, on code already written.

## Steps

1. Run the quick search first (`rebuild-detector-quick`) for the job words. Keep its hits.
2. Run the island check with the repo's own copy, which reads this repo:
   ```bash
   python3 -S -B <repo>/.claude/hooks/island_check.py --strict
   ```
   Exit 1 names each island: new code with nothing joined. A missing file means the check is not installed. Say so.
3. Ask the owner before the judge: it makes one model call and sends the branch's
   changed code lines. Then run it with the repo's copy:
   ```bash
   python3 -S -B <repo>/.claude/hooks/judge_check.py --now
   ```
   A REDOES line names the existing file, a SIMPLER line what to do instead. The verdict can be wrong: read both files before acting on it.
4. Report in this shape:
   ```
   REBUILD DEEP CHECK: <repo>
   name search: <hits or none>
   islands:     <file, ...> | none
   judge:       <file> REDOES <existing file> | none | not run (owner declined) | not installed
   verdict:     extend <file> | keep (owner decides) | clean
   ```

## Rules

- Both checks read only. The judge remembers the lines it was sent in the repo's git folder, not in the files.
- A line is sent once: a second run says `nothing to say` until the code changes.
- A REDOES or an island is the owner's decision: he may allow the twin in `config/twins-allowed.txt`. Never edit that file.

## When

Before new code is kept, find out whether it is a rebuild - run the name search, then the island check (new code that joins no existing code) and the model judge (new code that redoes an existing file's job under new names). Use when new code is about to be committed or a session is ending with a new module, or when a rebuild is suspected. Spends one small model call.
