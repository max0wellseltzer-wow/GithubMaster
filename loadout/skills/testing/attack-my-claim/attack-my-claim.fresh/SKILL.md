---
name: attack-my-claim-fresh
description: Sends a fresh agent to break your result with four attacks before you report it. Use before claiming a model, number, fix or check is correct, or asked for a second opinion. Ask first.
---

# Attack my claim (fresh agent)

A claim you checked yourself is checked by the same mind that wanted it true. This version hands the claim,
and only the claim, to a new agent that has not seen your work, and asks it to break the claim. Rule and
attacks come from `workshop/vaults/rules/harness-keystone.md`, section 4.

## Cost (say this, then ask)

- One fresh agent session, about the size of the work it checks. Ask: "Start one fresh agent to attack this claim? It costs about one more session of the same work."

## Steps

1. Write the claim in one sentence, with its number and the exact command that produces it. Note the repo path
   and the commit.
2. Start a fresh subagent. Give it ONLY these lines:
   ```
   CLAIM: <the sentence>
   COMMAND: <the command that produces it>
   REPO: <path> at commit <sha>
   TASK: try to break the claim with each attack below, in a throwaway copy. Report each attack as BROKE or SURVIVED, with evidence.
   ATTACKS:
   (a) mutate the code: flip a sign, shift an index by one, swap train and test; the check must fail
   (b) feed a planted-failure input (must be rejected) and a null input (random data must not show a finding)
   (c) recompute every number from the raw files by a separate, slow implementation
   (d) delete future data and check the output does not change (look-ahead); also change the value being predicted and check its prediction does not move
   ```
   Do not send your reasoning, your past results, or what you hope it says.
3. Read the report. For each BROKE: fix it, then run the attacks again with a new fresh agent and the same wording.
4. Report what survived. Never write "correct": write "survived these attacks: <list>".
5. Surviving mutants that the attacks found are tests you owe: list them.

## Report

```
CLAIM:    <sentence>
BROKE:    <attack>: <evidence>, or none
SURVIVED: <attack list>
OWED:     <tests to write from surviving mutants>, or none
```

## Rules

- Attack in a copy. Never change the working folder while attacking.
- The fresh agent gets the claim only. Give it more and the attack is weaker.

## When

Test a result you are about to report by sending an independent fresh agent, which has never seen your reasoning, to break it with four fixed attacks. Use before saying a model, a number, a fix or a check is correct, or when the user asks for a second opinion on a result. Costs one extra session; ask first.
