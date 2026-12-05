---
name: traps-ledger-list
description: List the traps this repo paid for, newest first, each with its cost and the rule that stops it. Use at the start of a risky step, before a push or a revert, or when the user asks what has gone wrong here before. Reads only.
---

# Traps ledger (list)

The traps ledger keeps each mistake the repo paid for, with the rule for next time. Reading it before a risky step
costs less than repeating the mistake.

## Steps

1. Print the newest ten traps, newest first, from the repo root:
   ```bash
   python -S -B {{GHM}}/loadout/skills/carry/traps-ledger/traps.py list 10
   ```
   Pass another number to see more.
2. Match the rules against the step you are about to take. Name each rule that applies.
3. If the ledger says "no traps yet", say so. Do not invent a trap.
4. Give the report in this shape:

```
TRAPS
shown:   <count>
applies: <each rule that matches the step ahead, or none>
```

## Rules

- Read only. Adding a trap is traps-ledger-add, with a yes.
- A rule that does not match the step is not a reason to stop. Say which rule applied and why.
