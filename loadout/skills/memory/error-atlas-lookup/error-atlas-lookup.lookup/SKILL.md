---
name: error-atlas-lookup-lookup
description: Look up one error in this repo's error atlas and get the fix a past session passed for the same error. Use when a command fails, when the user says this error happened before, or before a long hunt for an error line. Reads only.
---

# Error atlas lookup (lookup)

The error atlas keeps errors this repo's sessions already fixed, with the command that passed. This looks one
error up, so a known error comes back with its fix, not another hunt.

## Steps

1. Copy the error text exactly. Use the last traceback line, or the line that names the error. Keep the numbers,
   paths and quotes: the script blurs them itself.
2. Run the lookup from the repo root:
   ```bash
   python -S -B {{GHM}}/loadout/skills/memory/error-atlas-lookup/error_lookup.py . --text "<error line>"
   ```
   For a long error, pipe it instead:
   ```bash
   python -S -B {{GHM}}/loadout/skills/memory/error-atlas-lookup/error_lookup.py . < error.txt
   ```
3. Read the answer:
   - **EXACT MATCH**: the same error was seen and a command passed after it. Check that the "edited" files
     still match the code now, then try the "passed" command.
   - **NEAR MATCH**: the same kind of error, with other names or numbers. Check each candidate before use.
   - **NO MATCH**: the atlas has nothing. Hunt it fresh. The error atlas hook keeps the fix once a command of the
     same program passes.
4. Give the report in this shape:

```
ERROR LOOKUP
error:   <the error line>
result:  EXACT | NEAR | NONE
seen:    <date of the match, or ->
fix:     <the passed command, or ->
next:    <exact next step>
```

## Rules

- A match is a lead, never a cure. Say so in the report.
- Read only. Never edit `.claude/error-atlas.jsonl`.
- If the repo has no atlas file, the result is NONE. Say "no atlas file here" in the report.
