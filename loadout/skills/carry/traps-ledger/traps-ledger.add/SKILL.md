---
name: traps-ledger-add
description: Record a trap the repo paid for - what went wrong, what it cost, and the one rule that stops the next session paying again. Use when a mistake cost real time or a revert, or when the user says never do that again. Asks before it writes.
---

# Traps ledger (add)

A trap is a mistake that was paid for, once. The rule that stops it is the cheap part to keep. This writes one trap
with its rule into the repo's traps ledger, so the next session reads the rule before it repeats the mistake.

## Steps

1. Write the three fields in plain words, each under 300 characters:
   - **trap**: what went wrong, in one line
   - **cost**: what it cost (time, a revert, a lost file, money)
   - **rule**: the one rule for next time, as an instruction
2. Show the user the three fields and the file: the ledger in the repo's git folder (`ghm-traps.jsonl`, never tracked).
   Ask: "Write this trap to the ledger? (yes or no)". Stop and wait for yes.
3. On yes, run from the repo root:
   ```bash
   python -S -B {{GHM}}/loadout/skills/carry/traps-ledger/traps.py add "<trap>" "<cost>" "<rule>"
   ```
   It prints "written" or the reason it refused (empty field, too long, or already there).
4. Give the report in this shape:

```
TRAP (added)
trap:  <trap>
cost:  <cost>
rule:  <rule>
file:  <git folder>/ghm-traps.jsonl
```

## Rules

- Ask before every write. A trap is a claim about the repo that the user has not yet agreed.
- One trap per call. Never merge two mistakes into one.
- The rule must be something a session can do. "Be careful" is not a rule.
