---
name: rent-ledger
description: "Shows what each piece in a preset bought: cost and quality with and without it, per question. Use when a preset has many pieces, before recommending it, or asked 'which piece does the saving'. Reads only."
---

# Rent ledger

A piece pays rent only if the preset without it costs more, or answers worse. The bench keeps a leave-one-out
arm for each piece (`<preset>~<piece>`) and this report sets each piece's absence cost against the whole preset.

## Cost

No model is used. It reads `usage.txt` and prints a table of rows by question.

## Steps

1. Run the report:
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --rent
   ```
2. Read each row: the piece's absence cost (what the preset costs more without it), the cost with and without
   each side, the right answers with and without, and the verdict (RECEIPT, too few runs, or other).
3. Mark each piece: RECEIPT means it pays. Too few runs means the arm needs more runs: `ab-arms-full`.
4. Check the date: a row is stale when its before and after are more than 7 days apart (the bench says STALE).
   Bench both again on the same day before deciding.
5. A piece with no receipt and a cost-free absence: propose cutting it. Show the user; do not edit the preset.

## Report

```
PRESET:   <preset>
PAYS:     <piece>: absence costs +<x>%, right <with>/<without>, RECEIPT
UNPROVEN: <piece>: too few runs (<n>)
CUT?:     <piece>: no receipt, absence costs nothing (propose; not done)
STALE:    <rows past 7 days, or none>
```

## Rules

- Only rows with the same pieces' hash count (the bench's `pieces_sha`). A changed piece is a different piece.
- A piece is never cut from a preset by this skill. The user decides.

## When

For each piece in a preset, show what it bought - the cost and quality with it against the same preset with that piece left out, per question, and cut a piece that earns no receipt. Use when a preset has many pieces, before recommending a preset, or to find which piece does the saving. Reads only.
