---
name: attack-my-claim-self
description: Attacks your own result with four fixed attacks before reporting it. Use when a fresh agent is too costly for a small claim, or as a first pass before attack-my-claim-fresh. Not independent.
---

# Attack my claim (self)

The same four attacks as `attack-my-claim-fresh`, run by you, now. Cheaper: no second session. Weaker: you
wrote the claim and you know where you looked. So the report never says "independent".

## Steps

1. Write the claim in one sentence, with its number and the exact command that produces it.
2. Make a throwaway copy of the repo's code for the attacks: `cp -r <repo> <scratch>/attack`. Never attack the working folder.
3. Run each attack in the copy and record BROKE or SURVIVED with evidence:
   - (a) mutate: flip a sign, shift an index by one, swap train and test in the copy. The claim's check must fail.
   - (b) feed a planted-failure input (must be rejected) and a null input (random data must not give a finding).
   - (c) recompute every number from the raw files with a separate, slow, simple implementation.
   - (d) delete the future data from the copy and confirm the output is unchanged. A leak can sit inside the value being predicted, which deleting the future does not touch: also change that value and confirm its prediction does not move.
4. Any BROKE: fix the claim or the code, then run all four again.
5. Report the survivors and say the attacks were self-run.

## Report

```
CLAIM:    <sentence>
BROKE:    <attack>: <evidence>, or none
SURVIVED: <attack list>, self-run (not independent)
OWED:     <tests to write from surviving mutants>, or none
```

## Rules

- Do not write "correct" or "verified". Write "survived these attacks".
- If an attack cannot be run (no raw data, no future data to delete), say which and why. Do not skip it silently.

## When

Attack your own result yourself, in the same session, with the four fixed attacks, before you report it. Use when a fresh agent is too costly for a small claim, or as a quick first pass before attack-my-claim-fresh. Cheaper, but not independent; the report says so.
