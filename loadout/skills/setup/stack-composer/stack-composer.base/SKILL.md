---
name: stack-composer
description: Builds a custom named stack of pieces and checks they exist and their programs are installed. Use when asked to "make a stack" or 'which pieces should I combine'. Drafts only; saves after a yes.
---

# Stack composer

A stack is a file of pieces, one per line, in the order they install. A piece is a guard, a check or a tool. A
stack can include another stack's pieces first. This skill helps the owner write one and checks it before it is
saved.

## Steps

1. Ask what the stack is for, in one sentence, and which pieces they want. If they do not know the pieces, run:
   ```bash
   python -B {{GHM}}/loadout/applyGHM.py
   ```
   It prints every start and stack. Show the pieces of the nearest stack by reading `{{GHM}}/loadout/stacks/<name>.txt`.
2. Write the draft in the stack format, one piece per line, with a comment line at the top saying what it is for:
   ```
   # <one sentence: what this stack is for>
   stack <name to include first, if any>
   kits/limit/deny/deny.base
   guards/dupes/dupes.graph
   ```
   Piece names may be the last part only (`deny.base`), as the installer accepts them.
3. Save the draft to a file outside GithubMaster (for example in your scratch folder), then check it:
   ```bash
   python -B {{GHM}}/loadout/skills/setup/stack-composer/stack_check.py <draft.txt>
   ```
4. Fix each line the check names. A `NEEDS <program>` line is not an error in the draft: show it to the owner,
   with the install command from `{{GHM}}/loadout/README.md`.
5. Show the owner the final draft and ask: "Save this as stacks/<name>.txt in GithubMaster? That is a change to
   GithubMaster itself. Yes or no?" Save it only after a yes, and only where the owner says.
6. Report:
   ```
   STACK: <name> (<n> pieces, <k> includes)
   check: OK | <faults>
   needs: <programs not on this PC, or none>
   saved: <path, or not saved>
   ```

## Rules

- Never save into GithubMaster without a yes in this conversation.
- Keep the draft to what the owner asked for. Do not add pieces "because they help".
- A `with` or `without` line is a workspace's own choice, not part of a stack. Leave it out of the draft.

## When

Build a stack, a named list of pieces for a workspace, from what the owner needs, and check that every piece and included stack exists and that the programs it needs are on this PC. Use when someone wants their own stack of pieces, says "make a stack", or asks which pieces to combine. Writes a draft only; the stack is saved to GithubMaster only after a yes.
