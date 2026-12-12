---
name: rebuild-detector-deep
description: Before new code is kept, find out whether it is a rebuild - run the name search, then the island check (new code that joins no existing code) and the model judge (new code that redoes an existing file's job under new names). Use when new code is about to be committed or a session is ending with a new module, or when a rebuild is suspected. Spends one small model call.
---

# Rebuild detector (deep)

A rebuild can hide from the name search: the same job, new names, joined to the old code. The island check
catches new code that joins nothing that exists. The judge reads the new file's docstring and names and asks
whether it redoes an existing file's job. Use this after the quick search, on code already written.

## Steps

1. Run the quick search first (`rebuild-detector-quick`) for the job words. Keep its hits.
2. Run the island check with the repo's own copy, which reads this repo:
   ```bash
   python3 -S -B <repo>/.claude/hooks/island_check.py --strict
   ```
   Exit 1 names each island: new code with nothing joined. A missing file means the check is not installed. Say so.
3. Ask the owner before the judge: it makes one small model call (about 2,000 tokens) and reads the new
   files' docstrings and names. Then run it with the repo's copy:
   ```bash
   python3 -S -B <repo>/.claude/hooks/judge_check.py
   ```
   A REDOES verdict names the existing file. The verdict can be wrong: read both files before acting on it.
4. Report in this shape:
   ```
   REBUILD DEEP CHECK: <repo>
   name search: <hits or none>
   islands:     <file, ...> | none
   judge:       <file> REDOES <existing file> | none | not run (owner declined) | not installed
   verdict:     extend <file> | keep (owner decides) | clean
   ```

## Rules

- Both checks read only. The judge keeps its verdict in the repo's git folder, not in the files.
- A judged file is not judged again until its content changes. Say so if a verdict looks old.
- A REDOES or an island is the owner's decision: he may allow the twin in `config/twins-allowed.txt`. Never edit that file.
