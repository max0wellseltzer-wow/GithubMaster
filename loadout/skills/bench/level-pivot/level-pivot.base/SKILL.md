---
name: level-pivot
description: Moves a bet up a level (words, memory, tool, setting, hook, gate, guard) after two misses on one question. Use after two failed fixes to a bench question, or a bet keeps landing at one level. Writes nothing until asked.
---

# Level pivot

Advice that the model may ignore (a line of text) keeps failing the same way when the next bet is another line
of text. The rule from GithubMaster's bench: after two misses at one level, the next bet moves one level up.

## Steps

1. Read the level list, in order from weakest to strongest (reads only):
   ```bash
   grep -n -A8 "^LEVELS" {{GHM}}/workshop/bench/evolveGHM.py
   ```
   The order is: text, memory, tool, setting, hook, gate, guard.
2. List the bets and their levels:
   ```bash
   python3 -B {{GHM}}/workshop/bench/evolveGHM.py show
   ```
3. Find each question that two or more bets on the same piece named as a fix, at the same level, and that is
   still not fixed (the bet verdicts are not EFFECTIVE for it). Those are the pivots.
4. For each pivot, name the next level up from the list. Stop at guard: above it is no more force. A pivot already at
   guard has no next level: say so, and ask the user what to do next. Do not propose another bet at guard.
5. Write the next bet with the same fields as `settle-bets` (failed, cause, fix, fixes, risks, level), at the new level.
   Writing a bet appends to the ledger: show the user the fields and wait for yes before running the bet command:
   ```bash
   python3 -B {{GHM}}/workshop/bench/evolveGHM.py bet <sheet> <arm> --piece <kind/thing/variant> --level <level> --failed "..." --cause "..." --fix "..." --fixes q1 --risks q3
   ```
6. Check the new fix does not name the answer to the question. A piece that names the answer is FITTED: it is an
   answer key, not a mechanism.

## Report

```
PIVOT:    <question>: missed by <n> bets at <level>
NEXT:     <piece>, level <new level>: <one-line fix>
BET:      written | waiting for yes
```

## Rules

- Pivot only after two misses at one level. One miss is noise until a second run says otherwise.
- The new level must be higher, never the same. Words again is not a pivot.
- Ask before writing a bet: it is a ledger entry.

## When

When two bets at the same level have both missed one question, move the next bet one level up, from words to memory, tool, setting, hook, gate or guard. Use after two failed fixes to one bench question, or when a bet keeps landing at the same level. Shows the level list and the pivot rule; writes nothing until asked.
