---
name: wayfinder-ticket-open
description: "Opens a new wayfinder ticket: number, slug, question, blockers, type. Use when a map needs a new question answered, or a finding splits into new work. Asks before writing."
---

# Wayfinder ticket (open)

A map grows by its open questions. A ticket states one question, what blocks it, and what kind of work answers it, so
the next session can see the frontier. This writes one new ticket after the user says yes.

## Steps

1. Ask for the question in one sentence, the map folder, and the tickets it waits on. Give your best guess for the blockers.
2. Choose the type: `research` (read and find out), `prototype` (build a small test), `grilling` (ask the user questions),
   or `task` (do a known job).
3. Choose a slug: two to four words, lower case, joined with `-`.
4. Plan the ticket without writing it:
   `python3 -B {{GHM}}/loadout/skills/vault/wayfinder-ticket/ticket.py open <map folder> <slug> "<question>" --blocked-by "<ids or none>" --type <type>`
5. Show the planned file and ask: "Open this ticket in <map folder>?" Wait for a yes.
6. After a yes, run the same command with `--write` at the end.
7. Show the new frontier line: `python3 -B {{GHM}}/loadout/skills/vault/wayfinder-ticket/ticket.py frontier <map folder>`.

## Rules

- One question per ticket. Two questions are two tickets.
- Blockers are ticket numbers that exist. Check with the frontier command first.
- A ticket is never written without the yes.

## When

Open a new ticket on a wayfinder map - the next number, a slug, the question, the blocking tickets and the type (research, prototype, grilling or task). Use when a map needs a new question answered, or when a finding splits into a new piece of work. Shows the file first and asks before writing it.
