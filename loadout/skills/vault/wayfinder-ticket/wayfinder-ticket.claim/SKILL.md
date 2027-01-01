---
name: wayfinder-ticket-claim
description: Claims one open wayfinder ticket for a worker. Use when starting work on a frontier ticket, right after choosing it. Refuses tickets not open, asks before writing.
---

# Wayfinder ticket (claim)

Two sessions on the same ticket waste work and write two answers. A claim marks the ticket as taken, with a name, before
work starts.

## Steps

1. Choose a ticket from the frontier (wayfinder-ticket-frontier). Note its file: `NN-<slug>.md`.
2. Name the worker in a few words, for example `this session, <date>`.
3. Plan the claim without writing it:
   `python3 -B {{GHM}}/loadout/skills/vault/wayfinder-ticket/ticket.py claim <ticket.md> "<who>"`
4. If it says REFUSED, the ticket is not open. Choose another from the frontier.
5. Show the planned change and ask: "Claim <ticket> for <who>?" Wait for a yes.
6. After a yes, run the same command with `--write`.
7. Work on the ticket's question only. Write the answer when done, with wayfinder-ticket-close.

## Rules

- A claim is a status change only. It does not answer the question.
- Never take a ticket claimed by someone else. Ask the user to release it.

## When

Claim one open wayfinder ticket for a named worker, so no other session takes the same question. Use when starting work on a frontier ticket, right after choosing it from the frontier. Refuses any ticket that is not open. Asks before writing the claim.
