---
name: settle-bets
description: "Judges open bets on a piece against later bench rows: EFFECTIVE, PARTLY, MIXED, NO EFFECT or HARMFUL. Use after an edit is benchmarked, asked 'did that edit work', or to list bets and verdicts."
---

# Settle bets

A bet is written before the bench runs: the failure, the cause, the fix, the questions it should fix and the ones
it may break. Settling judges the bet against the rows that came after it. Nothing is run here; no session starts.

## Cost

No model is used. Settling reads `usage.txt` and appends its verdict to `changes.txt`.

## Steps

1. List the bets and their verdicts first (reads only):
   ```bash
   python3 -B {{GHM}}/workshop/bench/evolveGHM.py show
   ```
   Output: one line per bet, with its id, verdict (or `open`), the arm, the piece, its level, the fixes and risks.
2. Settle every open bet that has new rows:
   ```bash
   python3 -B {{GHM}}/workshop/bench/evolveGHM.py settle
   ```
   This writes one verdict per bet to `workshop/bench/changes.txt`. Run it once per new bench round.
3. Read each verdict block. It names the verdict, the questions that flipped, regressed or held, and a `next:` line.
4. Act on the next line:
   - EFFECTIVE: keep.
   - PARTLY: keep, and look again at the questions it missed.
   - MIXED or HARMFUL: the printed `roll back:` command is what to undo. Show it; do not run it. The user decides.
   - NO EFFECT: roll back, or bet again one level up (see `level-pivot`).
5. Read the flags: `STALE` (before and after more than 7 days apart: bench both again on one day), `once`
   (a question ran once: one run cannot show noise), `FITTED` (the piece names the answer: rewrite it as a mechanism).
6. For a bet outside GithubMaster's own bench, use `skill-bet-sealed` instead.

## Report

```
BET:      <id> <piece> (<level>)
VERDICT:  EFFECTIVE | PARTLY | MIXED | NO EFFECT | HARMFUL | open (no new rows)
FLIPPED:  <questions that changed for the better>
BROKE:    <questions that got worse>, or none
FLAGS:    <STALE | once | FITTED | none>
NEXT:     <keep | roll back: <command, not run> | bet one level up>
```

## Rules

- Never edit a bet after it is written: the bet is hashed, and an edited bet is not a bet.
- Settle counts only rows of the new version, run after the bet, on the bet's model. Other rows are not counted.
- Rolling back is the user's decision. Print the command; do not run it.

## When

Judge the open bets on a GithubMaster piece against the bench rows that came after them, and say EFFECTIVE, PARTLY, MIXED, NO EFFECT or HARMFUL with the next step. Use after a piece was edited and benchmarked again, when someone asks whether an edit worked, or to list bets and their verdicts. Reads and writes only the bet ledger.
