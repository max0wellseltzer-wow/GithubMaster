---
name: blind-judge
kind: decide
does: An outside helper that did not make the block reads it against its check: pass keeps it, fail sends it back.
in: last
out:
exits: pass, fail
cost: 1
---
Round {round}. Last step: {last}.

1. `python -B {{GHM}}/loadout/kits/guide/flow/flow.split/flow_split.py --judge now` prints the judge's brief: the block's out and check, nothing of how it was made.
2. Give it, word for word, to ONE read-only helper (Explore, or any agent with no edit tools), effort high.
   It ends with `VERDICT: PASS` or `VERDICT: FAIL: <why>` (the flow.split hook holds it to that).
3. Run the block's check yourself too. A verdict against a failing check is FAIL.
4. PASS: `python -B {{GHM}}/loadout/kits/guide/flow/flow.split/flow_split.py --done now "<the burst's hand-back, word for word>"` -> exit pass.
   FAIL: `python -B {{GHM}}/loadout/kits/guide/flow/flow.split/flow_split.py --fail now "<the judge's why>"` -> exit fail. The next round's brief carries the why; after
   three fails the block is STUCK and goes to the owner.
The note you pass to `done`: B<n> and the verdict line.
