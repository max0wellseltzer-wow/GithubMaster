---
name: bless-audit-report
description: Lists GithubMaster's proven defaults, HELD or MISSING with the receipt. Use after a settings change, or asked 'which proven settings are missing' or 'why is this default here'. Reads only.
---

# Bless audit (report)

A blessing is a setting or file that GithubMaster keeps on, or keeps off, for its own sessions, because a bench row
said so. Each blessing has its receipt. This report lists each one and whether the repo holds it.

## Steps

1. Run the audit on the repo folder:
   ```bash
   python -B {{GHM}}/loadout/blessGHM.py <repo>
   ```
2. Read each line: `HELD` (in place), `MISSING` (not in place), and the kind after it: `ON`, `KEPT-OFF`,
   `KEPT-ON` or `HEALTH`. Each line has its receipt on the next line.
3. Report in this shape:
   ```
   BLESSINGS <repo>: <held> of <total> held
   MISSING: <name> (<kind>): <what it does, from its line>
   HEALTH faults: <name>, or none
   receipt for each MISSING: <the receipt line>
   next: bless-audit-apply for the missing ones, after a yes
   ```

## Rules

- Read only.
- A `KEPT-OFF` line that is HELD means the lever is off on purpose, because it cost. Do not call it missing.
- Quote the receipt as written. Do not restate it as a promise.

## When

List GithubMaster's proven defaults for a repo, each HELD or MISSING with the bench receipt that proved it, so the owner sees which measured settings are not in place. Use after a settings change, or when someone asks "which proven settings are missing" or "why is this default here". Reads only; to apply the missing ones, use bless-audit-apply.
