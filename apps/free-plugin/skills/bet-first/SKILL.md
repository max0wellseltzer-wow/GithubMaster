---
name: bet-first
description: "Writes a short bet or pre-registration before any run or fix, hashes it, and settles it after as HELD, FAILED or UNREPRESENTATIVE. Use when asked to fix, test a hypothesis, compare options, tune something, or 'predict then check'. Stops moving the goalposts."
---

# Bet first

Moving the goalposts is the easiest way to fool yourself: look at results, then decide what "good" meant. Write the line first.

## Fix bet (five lines, before any edit)

- **Failed:** what went wrong, with evidence (error text, number).
- **Why:** the cause you believe, one sentence.
- **Change:** the edit, by file or step.
- **Moves:** the one check that must flip. Run it now and show it failing.
- **Risks:** what else could break, and the check that would show it.

Make only the change the bet names. Then run Moves and Risks and settle in one word:
- EFFECTIVE: Moves flipped, Risks held. Keep.
- PARTLY: improved, not flipped. Keep, write the next bet.
- MIXED: Moves flipped, a Risk broke. Ask the user.
- HARMFUL: Risk broke, Moves did not. Roll back.
- NO EFFECT: roll back; the Why was wrong. New bet with a new Why.

Two NO EFFECT in a row on one problem: stop, say what is known and not known.

## Prereg (for a test of a claim)

Write before running: hypothesis; data; pass/fail line and metric; keep / restrict / discard rule; number of looks; kill criteria. Also what result would show it failed (the falsifier).
Seal it: save as `prereg.txt` and run `python3 -I scripts/seal.py prereg.txt` (prints sha256 and writes `prereg.txt.sha256`). Before any verdict, run `python3 -I scripts/seal.py prereg.txt --check`; a mismatch means the plan changed: say so.

## Settle

HELD (the bet came true), FAILED (it did not), UNREPRESENTATIVE (the data could not test it). A null result is a full success. Number of looks: if the run repeats for any reason, the first run's verdict stands. Fixes made after seeing results are labelled exploratory.

## Predict, then check

Write the expected result of a check before running it; score it afterward ("predicted 3 failures, got 7"). Repeated misses mean the model of the problem is wrong.

## Limits

The hash proves the file did not change in this chat's sandbox; it is not a timestamp. Paste the hash in the chat so it is on the record.
