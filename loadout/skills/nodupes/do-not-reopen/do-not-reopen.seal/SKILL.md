---
name: do-not-reopen-seal
description: Seals a closed question or retired approach with its reason and what would reopen it. Use when the owner closes a line of work for good, or after a failed approach others would retry. Asks first.
---

# Do not reopen (seal)

Closing a question needs more than a note that it failed. The next session must see the reason, the evidence and the
condition for reopening, or it will try again. This adds one sealed section in the list's own shape.

## Steps

1. Ask the owner for four things, one at a time if needed:
   - the question or approach, in one line
   - the status: retired, failed, or collapsed
   - the reason it was closed, with the number or evidence that closed it
   - the reopening condition: the new object that would make it legal to look again
   Do not invent any of the four. A missing reason or condition means no entry yet.
2. Look for an existing section first, so nothing is sealed twice:
   ```bash
   python3 -S -B {{GHM}}/loadout/skills/nodupes/do-not-reopen/reopen_lookup.py <word1> <word2> [--list <file>]
   ```
3. Show the owner the section you will add, in the list's shape: a `## ` heading, `**Status:**`,
   `**Reason for sealing:**`, and `**Legal reopening requires:**`. Ask for a yes.
4. After the yes, append the section to the list file the owner names. Then run the lookup again and confirm the new
   heading is found.
5. Report in this shape:
   ```
   SEALED: <heading> in <list file>
   status:   <status>
   reopens:  <the condition>
   lookup:   found | not found (check the write)
   ```

## Rules

- Write only what the owner gave you, and only after his yes.
- A reopening condition must name a new object. "When there is time" is not one: say so and ask again.
- Do not seal a question because it is hard to answer. Seal it when it was tried and closed.

## When

Seal a closed question or retired approach into the do-not-reopen list, with the reason it was closed and the exact new object that would reopen it. Use when the owner closes a line of work for good, or after a failed approach others would otherwise retry. Writes to the list, so ask the owner first and write only what he gives.
