---
name: recall-probe-quick
description: Tests with a small planted probe whether facts survive a compaction. Use when a compaction or memory piece is in question and a cheap answer is enough. Costs model sessions; asks first.
---

# Recall probe (quick)

A summary can drop facts a session read. This plants coded facts in four real repo files, has a session read them,
then compacts one copy and asks both copies for every code. The score says how much the compaction lost. It is a
small test: a few runs can show a large loss, but not a small one.

## Steps

1. Tell the user before it runs: it starts two model sessions per run (one for the read, one per arm), so the cost
   is real. Name the model (default `haiku`) and ask: "Run the quick recall probe? (yes or no)". Stop and wait for yes.
2. On yes, use a new empty folder outside the repo for the output:
   ```bash
   OUT="$(mktemp -d)"
   python -S -B {{GHM}}/loadout/kits/remember/compact/compact.probe/recall_probe.py --from . --out "$OUT" --arm none=none --arm compact=compact --files 4 --model haiku
   ```
3. Read the lines it prints: one per arm, with the cost of each call. The score is right, said unknown, and wrong.
4. Give the report in this shape:

```
RECALL PROBE (quick)
files:   4
arms:    none, compact
none:    right <n> unknown <n> wrong <n>   cost <usd>
compact: right <n> unknown <n> wrong <n>   cost <usd>
loss:    <none right minus compact right, in facts>
out:     <folder path>
```

## Rules

- Ask before the run: every arm costs model calls.
- The probe runs on a copy of the repo's own files; the repo itself is not changed.
- With 4 planted facts, one lost fact is a quarter of the test. Say so, and use recall-probe-full before deciding.

## When

Test whether a session keeps the facts it read after a compaction, using a small planted probe - 4 files, 2 arms (no step, and compact). Use when a compaction or memory piece is in question and a cheap answer is enough. Costs model sessions; asks before it runs.
