---
name: regression-diff-arm
description: Shows what flipped, regressed, held or is noise between an arm's last two versions, regressions first. Use after a benchmarked piece edit, before a new bet, or asked 'what did that edit change'. Reads only.
---

# Regression diff (arm)

Compares an arm's newest version with the one before it, question by question. Regressions come first, because a
regression that no bet foresaw must be fixed before any new bet.

## Cost

Reads `usage.txt` only. No model is used.

## Steps

1. Pick the sheet (a part of its name is enough) and the arm (the preset name, or `bare`).
2. Run:
   ```bash
   python3 -B {{GHM}}/workshop/bench/evolveGHM.py diff <sheet> <arm>
   ```
3. Read the lines in this order: regressed, flipped, noise, held. A `noise` line is a question that was both RIGHT
   and WRONG under one version: it cannot be bet on and does not count.
4. For each regressed question, run the question view to see how each run went:
   ```bash
   python3 -B {{GHM}}/workshop/bench/evolveGHM.py diff <sheet> <arm> --why <question>
   ```
   Or use `regression-diff-question` for the transcripts.
5. If a regression has no bet naming it, say so: it is unforeseen, and it comes before the next bet.
6. To find which piece caused it, the bench's leave-one-out arm is `<preset>~<piece>` (see `rent-ledger`).

## Report

```
ARM:       <arm> on <sheet>, versions <old sha> -> <new sha>
REGRESSED: <question>, or none
FLIPPED:   <question> (wrong -> right) or (right -> wrong)
NOISE:     <question>, or none
HELD:      <count>
NEXT:      <fix the regression first | bet on a flipped question | nothing to do>
```

## Rules

- A version with fewer than two runs a question cannot show a flip. Say "once" for such questions.
- Do not call a regression a fix by reading the pieces' text. Only the rows count.

## When

Show every question that flipped, regressed, held, or is noise between a bench arm's last two versions, regressions first. Use after a piece is edited and benchmarked, before any new bet, or when someone asks what an edit changed. Reads only; no session starts.
