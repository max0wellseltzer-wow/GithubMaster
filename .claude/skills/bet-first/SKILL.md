---
name: bet-first
description: Before a fix, writes the bet (what failed, why, the change, what it should move, what it risks), then settles it after. Use when about to fix or change behaviour, or asked 'did that fix pay off'.
disable-model-invocation: true
---

evolveGHM's loop for any change in any repo, not only the bench: a bet is written before the edit and settled after.
No bet, no edit. One bet per change.

## Steps

1. Before touching a file, write the bet in chat, five lines, no more:
   - **Failed:** what went wrong, with the evidence (error text, test name, number).
   - **Why:** the cause you believe. One sentence.
   - **Change:** the edit, by file.
   - **Moves:** the one check that must flip (a test, a command's output, a number). Run it now and show it failing.
   - **Risks:** what else could break. Name the check that would show it.
2. Make the change. Only the change the bet names.
3. Run the **Moves** check and the **Risks** check. Show both outputs.
4. Settle it in one word, the way evolveGHM does:
   - **EFFECTIVE**: Moves flipped, Risks held. Keep.
   - **PARTLY**: Moves improved but did not flip. Keep, write the next bet.
   - **MIXED**: Moves flipped, a Risk broke. Ask Max.
   - **HARMFUL**: a Risk broke, Moves did not flip. Roll back.
   - **NO EFFECT**: nothing moved. Roll back; the Why was wrong. Write a new bet with a new Why.
5. Two NO EFFECT in a row on one problem: stop and say what you know and do not know.

In GithubMaster itself, a bet on a piece goes in `workshop/bench/changes.txt` through
`python workshop/bench/evolveGHM.py` instead, so the bench settles it.
