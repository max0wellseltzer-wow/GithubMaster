---
name: savings-odds
description: Says how likely each measured saving in usage.txt is plain luck and marks SAVES or COSTS. Use when someone quotes a percent saving, before reporting one, or a result looks too good. Reads only.
---

# Savings odds

A saving found in a few runs can be luck. This mode counts every question a piece was tried on, all together,
and works out by relabelling the runs how often a saving that big would show up by chance. Known only from the
bench's own rows; it does not run anything new.

## Cost

No model is used. It reads `usage.txt` and prints a table. It takes about a second.

## Steps

1. Run it:
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --odds
   ```
2. Read the header line: how many comparisons, and how many of the called savings are expected to be wrong.
3. Read each row: piece or whole preset, number of questions, runs with and without, its absence cost, the chance
   it is nothing, the right answers with and without, and the call (SAVES, COSTS, or `not shown yet`).
4. Quote a saving only with its chance and its run counts, copied from the table, with `usage.txt` as the source.
5. A `not shown yet` row is not a result. Do not quote it as a saving.

## Report

```
CALLED:   <n> savings, about <k> expected wrong (from the header)
SAVES:    <piece or preset>: <absence cost>, chance it is nothing <p>, runs <with>/<without>
COSTS:    <piece>: <cost>, chance <p>
NOT YET:  <count> rows not shown yet
SOURCE:   workshop/bench/usage.txt, benchGHM.py --odds
```

## Rules

- Copy the numbers exactly from the output. Do not round a chance to make it look smaller.
- A saving on one question with few runs is at best a lead. Use `rent-ledger` and `ab-arms-full` for a receipt.

## When

Say how likely each measured saving in usage.txt is to be plain luck, by relabelling every question a piece was tried on together, and mark which savings the bench calls SAVES or COSTS. Use when someone quotes a percent saving, before reporting a saving, or when a result looks too good. No session starts; reads only.
