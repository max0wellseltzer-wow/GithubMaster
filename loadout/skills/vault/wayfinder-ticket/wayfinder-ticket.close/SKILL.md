---
name: wayfinder-ticket-close
description: Closes a wayfinder ticket with its Resolution and a one-line map decision. Use when a ticket's question has an answer, test result or decision. Asks before writing.
---

# Wayfinder ticket (close)

A closed ticket unblocks the tickets that wait on it. The answer must sit in the ticket, so the next session does not
ask the question again. This writes the answer and the date, then records one line for the map.

## Steps

1. Write the resolution: the answer in two to five sentences, with the number or the source that shows it.
2. Plan the close without writing it:
   `python3 -B {{GHM}}/loadout/skills/vault/wayfinder-ticket/ticket.py close <ticket.md> "<resolution>"`
3. Show the planned resolution and the decision line the command printed. Ask: "Close <ticket> with this answer?" Wait.
4. After a yes, run the same command with `--write`.
5. Ask: "Add this line to the Decisions in <map>/MAP.md?" Add it only after a second yes, at the end of that section.
6. Show the frontier again, so the user sees which tickets are now unblocked.

## Rules

- The resolution is the answer, not the story of how it was found.
- A ticket whose answer is "no" or "dead" is closed too. The question is still answered.
- A ticket is never closed on a guess. If the answer is a guess, say so and keep it open.

## When

Close a wayfinder ticket with its answer under Resolution, mark it closed with today's date, and produce the one-line decision for the map. Use when a ticket's question has an answer, a test result or a decision. Shows the resolution first and asks before writing; the map itself is changed only after a second yes.
